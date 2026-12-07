from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from backend.extensions import db
from backend.models import User, Extracurricular, Schedule, Session, Registration, Student, Kelas, Attendance, Achievement, AuditLog
from backend.auth import role_required, audit_log, get_current_user
from datetime import date, datetime
from backend.utils import HARI, teks, sel_aman

koordinator_bp = Blueprint("koordinator", __name__)


# =============================================================================
# Dashboard Koordinator
# =============================================================================
@koordinator_bp.route("/dashboard")
@role_required(["koordinator"])
def dashboard():
    user = get_current_user()
    total_ekskul = Extracurricular.query.filter_by(is_active=True).count()
    total_pendaftaran = Registration.query.count()
    total_disetujui = Registration.query.filter_by(status="approved").count()
    total_pending = Registration.query.filter(Registration.status.in_(["pending", "waiting_list"])).count()
    total_sesi = Session.query.count()

    pending_regs = Registration.query.filter(Registration.status.in_(["pending", "waiting_list"]))\
        .order_by(Registration.registered_at.asc())\
        .all()

    return render_template("dashboard/koordinator.html",
                           user=user,
                           total_ekskul=total_ekskul,
                           total_pendaftaran=total_pendaftaran,
                           total_disetujui=total_disetujui,
                           total_pending=total_pending,
                           total_sesi=total_sesi,
                           registrations=pending_regs)


def baca_form_ekskul():
    """Kembalikan (data, pesan_galat)."""
    name = teks(request.form, "name")
    quota = request.form.get("quota", type=int)
    supervisor_id = request.form.get("supervisor_id", type=int)
    if not name:
        return None, "Nama ekskul wajib diisi."
    if quota is None or not 1 <= quota <= 1000:
        return None, "Kuota harus angka 1-1000."
    if supervisor_id and not User.query.filter_by(id=supervisor_id, role="pembina", is_active=True).first():
        return None, "Pembina tidak valid."
    return {"name": name, "description": request.form.get("description"), "quota": quota,
            "supervisor_id": supervisor_id, "category": teks(request.form, "category", 100)}, None


# =============================================================================
# Manajemen Ekskul
# =============================================================================
@koordinator_bp.route("/ekskul")
@role_required(["koordinator"])
def manajemen_ekskul():
    ekskul_list = Extracurricular.query.all()
    return render_template("koordinator/ekskul.html", user=get_current_user(), ekskul_list=ekskul_list)


@koordinator_bp.route("/ekskul/tambah", methods=["GET", "POST"])
@role_required(["koordinator"])
def tambah_ekskul():
    user = get_current_user()
    pembina_list = User.query.filter_by(role="pembina", is_active=True).all()

    if request.method == "POST":
        data, galat = baca_form_ekskul()
        if galat:
            flash(galat, "error")
            return redirect(url_for("koordinator.tambah_ekskul"))
        name, quota, supervisor_id = data["name"], data["quota"], data["supervisor_id"]
        ekskul = Extracurricular(**data)
        db.session.add(ekskul)
        db.session.commit()

        audit_log("tambah_ekskul", "extracurriculars", record_id=ekskul.id,
                  old_values=None, new_values={"name": name, "quota": quota, "supervisor_id": supervisor_id})
        flash("Ekskul berhasil ditambahkan.", "success")
        return redirect(url_for("koordinator.manajemen_ekskul"))

    return render_template("koordinator/tambah_ekskul.html", user=user, pembina_list=pembina_list)


@koordinator_bp.route("/ekskul/<int:ekskul_id>/edit", methods=["GET", "POST"])
@role_required(["koordinator"])
def edit_ekskul(ekskul_id):
    user = get_current_user()
    ekskul = Extracurricular.query.get_or_404(ekskul_id)
    pembina_list = User.query.filter_by(role="pembina", is_active=True).all()

    if request.method == "POST":
        old_values = {"name": ekskul.name, "quota": ekskul.quota, "supervisor_id": ekskul.supervisor_id}

        data, galat = baca_form_ekskul()
        if galat:
            flash(galat, "error")
            return redirect(url_for("koordinator.edit_ekskul", ekskul_id=ekskul.id))
        for kunci, nilai in data.items():
            setattr(ekskul, kunci, nilai)
        db.session.commit()

        audit_log("edit_ekskul", "extracurriculars", record_id=ekskul.id,
                  old_values=old_values, new_values={"name": ekskul.name, "quota": ekskul.quota, "supervisor_id": ekskul.supervisor_id})
        flash("Ekskul berhasil diupdate.", "success")
        return redirect(url_for("koordinator.manajemen_ekskul"))

    return render_template("koordinator/edit_ekskul.html", user=user, ekskul=ekskul, pembina_list=pembina_list)


# =============================================================================
# Manajemen Jadwal Induk
# =============================================================================
@koordinator_bp.route("/jadwal")
@role_required(["koordinator"])
def manajemen_jadwal():
    jadwal_list = db.session.query(Schedule, Extracurricular)\
        .join(Extracurricular, Schedule.extracurricular_id == Extracurricular.id)\
        .all()
    jadwal_list.sort(key=lambda r: (HARI.index(r[0].day_of_week) if r[0].day_of_week in HARI else 9, r[0].start_time))
    return render_template("koordinator/jadwal.html", user=get_current_user(), jadwal_list=jadwal_list)


@koordinator_bp.route("/jadwal/tambah", methods=["GET", "POST"])
@role_required(["koordinator"])
def tambah_jadwal():
    user = get_current_user()
    ekskul_list = Extracurricular.query.filter_by(is_active=True).all()
    hari_list = HARI

    if request.method == "POST":
        ekskul_id = request.form.get("ekskul_id", type=int)
        day_of_week = request.form.get("day_of_week")
        start_time_raw = request.form.get("start_time")
        end_time_raw = request.form.get("end_time")
        location = teks(request.form, "location")

        if not start_time_raw or not end_time_raw:
            flash("Jam mulai dan jam selesai harus diisi.", "error")
            return redirect(url_for("koordinator.tambah_jadwal"))

        try:
            start_time = datetime.strptime(start_time_raw, "%H:%M").time()
            end_time = datetime.strptime(end_time_raw, "%H:%M").time()
        except ValueError:
            flash("Format jam tidak valid. Gunakan format HH:MM.", "error")
            return redirect(url_for("koordinator.tambah_jadwal"))

        if day_of_week not in HARI or not db.session.get(Extracurricular, ekskul_id or 0):
            flash("Hari atau ekskul tidak valid.", "error")
            return redirect(url_for("koordinator.tambah_jadwal"))
        if end_time <= start_time:
            flash("Jam selesai harus setelah jam mulai.", "error")
            return redirect(url_for("koordinator.tambah_jadwal"))

        # Bentrok bila jamnya beririsan di lokasi yang sama atau untuk ekskul yang sama
        for lain in Schedule.query.filter_by(day_of_week=day_of_week).all():
            sama = lain.extracurricular_id == ekskul_id or (
                location and (lain.location or "").strip().lower() == location.lower())
            if sama and start_time < lain.end_time and end_time > lain.start_time:
                flash(f"Jadwal bentrok dengan {lain.extracurricular.name} ({lain.start_time:%H:%M}-{lain.end_time:%H:%M}).", "error")
                return redirect(url_for("koordinator.tambah_jadwal"))

        jadwal = Schedule(
            extracurricular_id=ekskul_id,
            day_of_week=day_of_week,
            start_time=start_time,
            end_time=end_time,
            location=location,
        )
        db.session.add(jadwal)
        db.session.commit()

        audit_log("tambah_jadwal", "schedules", record_id=jadwal.id,
                  old_values=None, new_values={"ekskul_id": ekskul_id, "day": day_of_week, "location": location})
        flash("Jadwal berhasil ditambahkan.", "success")
        return redirect(url_for("koordinator.manajemen_jadwal"))

    return render_template("koordinator/tambah_jadwal.html", user=user, ekskul_list=ekskul_list, hari_list=hari_list)


@koordinator_bp.route("/jadwal/<int:jadwal_id>/hapus", methods=["POST"])
@role_required(["koordinator"])
def hapus_jadwal(jadwal_id):
    jadwal = Schedule.query.get_or_404(jadwal_id)
    lama = {"ekskul_id": jadwal.extracurricular_id, "day": jadwal.day_of_week, "location": jadwal.location}
    Session.query.filter_by(schedule_id=jadwal.id).update({"schedule_id": None})
    db.session.delete(jadwal)
    db.session.commit()
    audit_log("hapus_jadwal", "schedules", record_id=jadwal_id, old_values=lama)
    flash("Jadwal dihapus.", "success")
    return redirect(url_for("koordinator.manajemen_jadwal"))


# =============================================================================
# Persetujuan Pendaftaran
# =============================================================================
@koordinator_bp.route("/persetujuan")
@role_required(["koordinator"])
def persetujuan_pendaftaran():
    pendaftaran = db.session.query(Registration, Student, Extracurricular)\
        .join(Student, Registration.student_id == Student.id)\
        .join(Extracurricular, Registration.extracurricular_id == Extracurricular.id)\
        .filter(Registration.status.in_(["pending", "waiting_list"]))\
        .order_by(Registration.registered_at.asc())\
        .all()
    return render_template("koordinator/persetujuan.html", user=get_current_user(), pendaftaran=pendaftaran)


@koordinator_bp.route("/persetujuan/<int:reg_id>/<action>", methods=["POST"])
@role_required(["koordinator"])
def proses_persetujuan(reg_id, action):
    user = get_current_user()
    reg = Registration.query.get_or_404(reg_id)

    if action not in ("setujui", "tolak"):
        flash("Aksi tidak valid.", "error")
        return redirect(url_for("koordinator.persetujuan_pendaftaran"))

    if reg.status not in ("pending", "waiting_list"):
        flash("Pendaftaran ini sudah diproses.", "error")
        return redirect(url_for("koordinator.persetujuan_pendaftaran"))
    if action == "setujui" and reg.extracurricular.current_count() >= reg.extracurricular.quota:
        flash("Kuota penuh. Tambah kuota ekskul terlebih dahulu.", "error")
        return redirect(url_for("koordinator.persetujuan_pendaftaran"))

    old_status = reg.status
    if action == "setujui":
        reg.status = "approved"
        reg.approved_by = user.id
        reg.approved_at = datetime.utcnow()
        flash("Pendaftaran disetujui.", "success")
    else:
        reg.status = "rejected"
        reg.approved_by = user.id
        reg.approved_at = datetime.utcnow()
        flash("Pendaftaran ditolak.", "success")

    db.session.commit()
    audit_log(f"persetujuan_{action}", "registrations", record_id=reg.id,
              old_values={"status": old_status}, new_values={"status": reg.status, "approved_by": user.id})

    return redirect(url_for("koordinator.persetujuan_pendaftaran"))


# =============================================================================
# Manajemen Pembina
# =============================================================================
@koordinator_bp.route("/pembina")
@role_required(["koordinator"])
def manajemen_pembina():
    pembina_list = User.query.filter_by(role="pembina").all()
    ekskul_list = Extracurricular.query.all()
    return render_template("koordinator/pembina.html", user=get_current_user(),
                           pembina_list=pembina_list, ekskul_list=ekskul_list)


# =============================================================================
# Rekap & Laporan
# =============================================================================
@koordinator_bp.route("/laporan")
@role_required(["koordinator"])
def rekap_laporan():
    ekskul_list = Extracurricular.query.all()
    laporan_data = []
    for ekskul in ekskul_list:
        total_anggota = Registration.query.filter_by(extracurricular_id=ekskul.id, status="approved").count()
        total_sesi = Session.query.filter_by(extracurricular_id=ekskul.id).count()
        laporan_data.append({
            "ekskul": ekskul.name,
            "total_anggota": total_anggota,
            "total_sesi": total_sesi,
        })

    if request.args.get("format") == "excel":
        import io
        import openpyxl
        from flask import send_file

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Rekap Ekskul"

        # Headers
        ws.append(["No", "Nama Ekstrakurikuler", "Total Anggota (Disetujui)", "Total Sesi Kegiatan"])
        for idx, item in enumerate(laporan_data, 1):
            ws.append([idx, sel_aman(item["ekskul"]), item["total_anggota"], item["total_sesi"]])

        # Format column width
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = col[0].column_letter
            ws.column_dimensions[col_letter].width = max(max_len + 3, 14)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = "Rekap_Ekstrakurikuler_Madrasah.xlsx"
        return send_file(output, as_attachment=True, download_name=filename, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    return render_template("koordinator/laporan.html", user=get_current_user(), laporan_data=laporan_data)