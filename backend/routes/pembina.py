from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify, current_app
from backend.extensions import db
from backend.models import User, Extracurricular, Schedule, Session, Attendance, Student, Registration, Material, MaterialFile, Achievement, SystemSetting
from backend.auth import role_required, audit_log, get_current_user, pembina_owns_ekskul, require_session_open
from datetime import date, datetime
from werkzeug.utils import secure_filename
import secrets
from backend.utils import sekarang_wib, teks

pembina_bp = Blueprint("pembina", __name__)


ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx', 'jpg', 'jpeg', 'png', 'zip', 'txt'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_pembina_ekskul_list(user):
    return Extracurricular.query.filter_by(supervisor_id=user.id, is_active=True).all()


# =============================================================================
# Dashboard Pembina
# =============================================================================
@pembina_bp.route("/dashboard")
@role_required(["pembina"])
def dashboard():
    user = get_current_user()
    ekskul_list = get_pembina_ekskul_list(user)

    recent_sessions = []
    for ekskul in ekskul_list:
        sessions = Session.query.filter_by(extracurricular_id=ekskul.id).order_by(Session.date.desc()).limit(3).all()
        recent_sessions.extend(sessions)

    today = sekarang_wib().date()
    upcoming_sessions = []
    total_sesi = 0
    if ekskul_list:
        ids = [e.id for e in ekskul_list]
        total_sesi = Session.query.filter(Session.extracurricular_id.in_(ids)).count()
        upcoming_sessions = Session.query.filter(
            Session.extracurricular_id.in_(ids),
            (Session.status == "dibuka") | ((Session.status == "terjadwal") & (Session.date >= today))
        ).order_by(Session.date.asc()).limit(10).all()

    return render_template("dashboard/pembina.html",
                           user=user, ekskul_list=ekskul_list,
                           recent_sessions=recent_sessions,
                           total_sesi=total_sesi,
                           upcoming_sessions=upcoming_sessions)


# =============================================================================
# Daftar Anggota Ekskul
# =============================================================================
@pembina_bp.route("/ekskul/<int:ekskul_id>/anggota")
@role_required(["pembina"])
def daftar_anggota(ekskul_id):
    user = get_current_user()
    if not pembina_owns_ekskul(user, ekskul_id):
        flash("Anda tidak mengelola ekskul ini.", "error")
        return redirect(url_for("pembina.dashboard"))

    ekskul = Extracurricular.query.get_or_404(ekskul_id)
    registrations = Registration.query.filter_by(extracurricular_id=ekskul_id, status="approved").all()
    siswa_list = [r.student for r in registrations]

    return render_template("pembina/anggota.html",
                           user=user, ekskul=ekskul, siswa_list=siswa_list)


# =============================================================================
# Buka Sesi Kegiatan
# =============================================================================
@pembina_bp.route("/sesi/buka", methods=["GET", "POST"])
@role_required(["pembina"])
def buka_sesi():
    user = get_current_user()
    ekskul_list = get_pembina_ekskul_list(user)

    if request.method == "POST":
        ekskul_id = request.form.get("ekskul_id", type=int)
        if not pembina_owns_ekskul(user, ekskul_id):
            flash("Anda tidak mengelola ekskul ini.", "error")
            return redirect(url_for("pembina.buka_sesi"))

        schedule_id = request.form.get("schedule_id", type=int)
        tanggal_raw = request.form.get("tanggal")
        notes = request.form.get("notes")

        if not tanggal_raw:
            flash("Tanggal pelaksanaan harus diisi.", "error")
            return redirect(url_for("pembina.buka_sesi"))

        try:
            tanggal = datetime.strptime(tanggal_raw, "%Y-%m-%d").date()
        except ValueError:
            flash("Format tanggal tidak valid. Gunakan YYYY-MM-DD.", "error")
            return redirect(url_for("pembina.buka_sesi"))

        ekskul = Extracurricular.query.get(ekskul_id)
        existing = Session.query.filter_by(extracurricular_id=ekskul_id, date=tanggal).first()
        if existing:
            flash("Sesi untuk tanggal ini sudah ada.", "error")
            return redirect(url_for("pembina.buka_sesi"))

        jadwal = db.session.get(Schedule, schedule_id) if schedule_id else None
        if schedule_id and (not jadwal or jadwal.extracurricular_id != ekskul_id):
            flash("Jadwal tidak sesuai dengan ekskul.", "error")
            return redirect(url_for("pembina.buka_sesi"))

        sesi = Session(
            extracurricular_id=ekskul_id,
            schedule_id=schedule_id,
            date=tanggal,
            status="dibuka",
            opened_by=user.id,
            opened_at=datetime.utcnow(),
            notes=notes,
        )
        db.session.add(sesi)
        db.session.commit()

        audit_log("buka_sesi", "sessions", record_id=sesi.id,
                  old_values=None, new_values={"ekskul_id": ekskul_id, "date": str(tanggal), "opened_by": user.id})

        flash(f"Sesi {ekskul.name} pada {tanggal_raw} telah dibuka.", "success")
        return redirect(url_for("pembina.daftar_sesi", ekskul_id=ekskul_id))

    jadwal_map = {}
    for ekskul in ekskul_list:
        schedules = Schedule.query.filter_by(extracurricular_id=ekskul.id).all()
        jadwal_map[ekskul.id] = [
            {
                "id": s.id,
                "day_of_week": s.day_of_week,
                "start_time": s.start_time.strftime("%H:%M") if s.start_time else "",
                "end_time": s.end_time.strftime("%H:%M") if s.end_time else "",
                "location": s.location or ""
            }
            for s in schedules
        ]

    return render_template("sesi/open.html",
                           user=user, ekskul_list=ekskul_list, jadwal_map=jadwal_map)


# =============================================================================
# Daftar Sesi per Ekskul
# =============================================================================
@pembina_bp.route("/ekskul/<int:ekskul_id>/sesi")
@role_required(["pembina"])
def daftar_sesi(ekskul_id):
    user = get_current_user()
    if not pembina_owns_ekskul(user, ekskul_id):
        flash("Anda tidak mengelola ekskul ini.", "error")
        return redirect(url_for("pembina.dashboard"))

    ekskul = Extracurricular.query.get_or_404(ekskul_id)
    sessions = Session.query.filter_by(extracurricular_id=ekskul_id).order_by(Session.date.desc()).all()

    return render_template("sesi/list.html", user=user, ekskul=ekskul, sessions=sessions)


# =============================================================================
# Absensi Siswa
# =============================================================================
@pembina_bp.route("/sesi/<int:session_id>/absensi", methods=["GET", "POST"])
@role_required(["pembina"])
def absensi(session_id):
    user = get_current_user()
    sesi, err = require_session_open(session_id)
    if err:
        flash(err, "error")
        return redirect(url_for("pembina.dashboard"))

    if not pembina_owns_ekskul(user, sesi.extracurricular_id):
        flash("Anda tidak mengelola ekskul ini.", "error")
        return redirect(url_for("pembina.dashboard"))

    ekskul = Extracurricular.query.get(sesi.extracurricular_id)
    registrations = Registration.query.filter_by(extracurricular_id=ekskul.id, status="approved").all()
    siswa_list = [r.student for r in registrations]

    existing_att = {a.student_id: a for a in Attendance.query.filter_by(session_id=session_id).all()}

    if request.method == "POST":
        for siswa in siswa_list:
            status = request.form.get(f"status_{siswa.id}")
            if status in ("hadir", "izin", "sakit", "alpa"):
                att = existing_att.get(siswa.id)
                if att:
                    att.status = status
                    att.recorded_by = user.id
                else:
                    att = Attendance(
                        session_id=session_id,
                        student_id=siswa.id,
                        status=status,
                        recorded_by=user.id,
                    )
                    db.session.add(att)
        db.session.commit()
        audit_log("absensi", "attendances", record_id=session_id,
                  old_values=None, new_values={"session_id": session_id, "recorded_by": user.id})
        flash("Absensi berhasil disimpan.", "success")
        return redirect(url_for("pembina.daftar_sesi", ekskul_id=ekskul.id))

    return render_template("sesi/absensi.html",
                           user=user, sesi=sesi, ekskul=ekskul,
                           siswa_list=siswa_list, existing_att=existing_att)


# =============================================================================
# Input Materi
# =============================================================================
@pembina_bp.route("/sesi/<int:session_id>/materi", methods=["GET", "POST"])
@role_required(["pembina"])
def input_materi(session_id):
    user = get_current_user()
    sesi, err = require_session_open(session_id)
    if err:
        flash(err, "error")
        return redirect(url_for("pembina.dashboard"))

    if not pembina_owns_ekskul(user, sesi.extracurricular_id):
        flash("Anda tidak mengelola ekskul ini.", "error")
        return redirect(url_for("pembina.dashboard"))

    ekskul = Extracurricular.query.get(sesi.extracurricular_id)
    materials = Material.query.filter_by(session_id=session_id).all()

    if request.method == "POST":
        title = teks(request.form, "title", 200)
        content = request.form.get("content")
        file = request.files.get("file")
        if not title:
            flash("Judul materi wajib diisi.", "error")
            return redirect(url_for("pembina.input_materi", session_id=session_id))

        file_path = file_name = data = None
        if file and file.filename:
            if not allowed_file(file.filename):
                flash("Format file tidak diizinkan. Gunakan berkas PDF, Dokumen (DOC/DOCX/PPT/XLS), Gambar (JPG/PNG), atau ZIP.", "error")
                return redirect(url_for("pembina.input_materi", session_id=session_id))
            ext = file.filename.rsplit(".", 1)[1].lower()
            dasar = secure_filename(file.filename.rsplit(".", 1)[0])[:80] or "berkas"
            file_path = f"sesi_{session_id}_{secrets.token_hex(4)}_{dasar}.{ext}"
            file_name = file.filename[-255:]
            data = file.read()

        materi = Material(
            session_id=session_id,
            title=title,
            content=content,
            file_path=file_path,
            file_name=file_name,
            uploaded_by=user.id,
        )
        if data is not None:
            materi.file = MaterialFile(data=data)
        db.session.add(materi)
        db.session.commit()

        audit_log("input_materi", "materials", record_id=materi.id,
                  old_values=None, new_values={"session_id": session_id, "title": title, "uploaded_by": user.id})

        flash("Materi berhasil ditambahkan.", "success")
        return redirect(url_for("pembina.input_materi", session_id=session_id))

    return render_template("sesi/materi.html",
                           user=user, sesi=sesi, ekskul=ekskul, materials=materials)


# =============================================================================
# Input Capaian
# =============================================================================
@pembina_bp.route("/sesi/<int:session_id>/capaian", methods=["GET", "POST"])
@role_required(["pembina"])
def input_capaian(session_id):
    user = get_current_user()
    sesi, err = require_session_open(session_id)
    if err:
        flash(err, "error")
        return redirect(url_for("pembina.dashboard"))

    if not pembina_owns_ekskul(user, sesi.extracurricular_id):
        flash("Anda tidak mengelola ekskul ini.", "error")
        return redirect(url_for("pembina.dashboard"))

    ekskul = Extracurricular.query.get(sesi.extracurricular_id)
    registrations = Registration.query.filter_by(extracurricular_id=ekskul.id, status="approved").all()
    siswa_list = [r.student for r in registrations]

    existing = {a.student_id: a for a in Achievement.query.filter_by(session_id=session_id).all()}

    setelan = SystemSetting.query.filter_by(key="kategori_capaian").first()
    level_list = [x.strip() for x in (setelan.value if setelan else "A,B,C,D,E").split(",") if x.strip()]

    if request.method == "POST":
        isian = []
        for siswa in siswa_list:
            score = (request.form.get(f"score_{siswa.id}") or "").strip().replace(",", ".")
            level = teks(request.form, f"level_{siswa.id}", 100)
            notes = teks(request.form, f"notes_{siswa.id}", 1000)
            if not (score or level or notes):
                continue
            try:
                nilai = float(score) if score else None
            except ValueError:
                nilai = -1
            if nilai is not None and not 0 <= nilai <= 100:
                flash(f"Skor {siswa.name} harus angka 0-100. Tidak ada data yang disimpan.", "error")
                return redirect(url_for("pembina.input_capaian", session_id=session_id))
            if level and level not in level_list:
                flash(f"Level {siswa.name} harus salah satu dari: {', '.join(level_list)}.", "error")
                return redirect(url_for("pembina.input_capaian", session_id=session_id))
            isian.append((siswa.id, nilai, level, notes))
        for student_id, nilai, level, notes in isian:
            ach = existing.get(student_id)
            if not ach:
                ach = Achievement(session_id=session_id, student_id=student_id)
                db.session.add(ach)
            ach.score, ach.level, ach.notes, ach.recorded_by = nilai, level, notes, user.id
        db.session.commit()
        audit_log("input_capaian", "achievements", record_id=session_id,
                  old_values=None, new_values={"session_id": session_id, "recorded_by": user.id})
        flash("Capaian berhasil disimpan.", "success")
        return redirect(url_for("pembina.daftar_sesi", ekskul_id=ekskul.id))

    return render_template("sesi/capaian.html",
                           user=user, sesi=sesi, ekskul=ekskul,
                           siswa_list=siswa_list, existing=existing, level_list=level_list)


# =============================================================================
# Tutup Sesi
# =============================================================================
@pembina_bp.route("/sesi/<int:session_id>/tutup", methods=["POST"])
@role_required(["pembina"])
def tutup_sesi(session_id):
    user = get_current_user()
    sesi = Session.query.get_or_404(session_id)

    if not pembina_owns_ekskul(user, sesi.extracurricular_id):
        flash("Anda tidak mengelola ekskul ini.", "error")
        return redirect(url_for("pembina.dashboard"))

    if sesi.status != "dibuka":
        flash("Sesi sudah ditutup.", "error")
        return redirect(url_for("pembina.daftar_sesi", ekskul_id=sesi.extracurricular_id))

    sesi.status = "selesai"
    sesi.closed_at = datetime.utcnow()
    db.session.commit()

    audit_log("tutup_sesi", "sessions", record_id=session_id,
              old_values=None, new_values={"status": "selesai", "closed_by": user.id})

    flash("Sesi telah ditutup.", "success")
    return redirect(url_for("pembina.daftar_sesi", ekskul_id=sesi.extracurricular_id))

# =============================================================================
# Rekap Sesi (baca saja)
# =============================================================================
@pembina_bp.route("/sesi/<int:session_id>/rekap")
@role_required(["pembina"])
def rekap_sesi(session_id):
    user = get_current_user()
    sesi = Session.query.get_or_404(session_id)
    if not pembina_owns_ekskul(user, sesi.extracurricular_id):
        flash("Anda tidak mengelola ekskul ini.", "error")
        return redirect(url_for("pembina.dashboard"))
    return render_template("sesi/rekap.html", user=user, sesi=sesi, ekskul=sesi.extracurricular,
                           attendances=sesi.attendances.all(), materials=sesi.materials.all(),
                           achievements=sesi.achievements.all())
