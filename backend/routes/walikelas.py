from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from backend.extensions import db
from backend.models import User, Student, Kelas, Registration, Attendance, Achievement, Extracurricular, Session
from backend.auth import role_required, audit_log, get_current_user, wali_can_access_student
from backend.utils import sel_aman

walikelas_bp = Blueprint("walikelas", __name__)


# =============================================================================
# Dashboard Wali Kelas
# =============================================================================
@walikelas_bp.route("/dashboard")
@role_required(["wali"])
def dashboard():
    user = get_current_user()
    # Ambil kelas yang diampu wali
    kelas = Kelas.query.filter_by(wali_kelas_id=user.id).first()
    siswa_list = []
    if kelas:
        siswa_list = Student.query.filter_by(class_id=kelas.id).all()

    # Statistik keikutsertaan
    total_siswa = len(siswa_list)
    total_ikut_ekskul = 0
    for s in siswa_list:
        regs = Registration.query.filter_by(student_id=s.id, status="approved").count()
        if regs > 0:
            total_ikut_ekskul += 1

    return render_template("dashboard/walikelas.html",
                           user=user, kelas=kelas, siswa_list=siswa_list,
                           total_siswa=total_siswa, total_ikut_ekskul=total_ikut_ekskul)


# =============================================================================
# Detail per Siswa
# =============================================================================
@walikelas_bp.route("/siswa/<int:student_id>")
@role_required(["wali"])
def detail_siswa(student_id):
    user = get_current_user()
    if not wali_can_access_student(user, student_id):
        flash("Anda tidak memiliki akses ke siswa ini.", "error")
        return redirect(url_for("walikelas.dashboard"))

    siswa = Student.query.get_or_404(student_id)
    registrations = Registration.query.filter_by(student_id=siswa.id, status="approved").all()
    attendances = db.session.query(Attendance, Session, Extracurricular)\
        .join(Session, Attendance.session_id == Session.id)\
        .join(Extracurricular, Session.extracurricular_id == Extracurricular.id)\
        .filter(Attendance.student_id == siswa.id)\
        .order_by(Session.date.desc())\
        .all()
    achievements = Achievement.query.filter_by(student_id=siswa.id).order_by(Achievement.recorded_at.desc()).all()

    return render_template("walikelas/detail_siswa.html",
                           user=user, siswa=siswa, registrations=registrations,
                           attendances=attendances, achievements=achievements)


# =============================================================================
# Daftar Siswa Kelas
# =============================================================================
@walikelas_bp.route("/daftar-siswa")
@role_required(["wali"])
def daftar_siswa():
    user = get_current_user()
    kelas = Kelas.query.filter_by(wali_kelas_id=user.id).first()
    siswa_list = Student.query.filter_by(class_id=kelas.id).all() if kelas else []
    return render_template("walikelas/daftar_siswa.html", user=user, kelas=kelas, siswa_list=siswa_list)


# =============================================================================
# Unduh Laporan Kelas
# =============================================================================
@walikelas_bp.route("/unduh-laporan")
@role_required(["wali"])
def unduh_laporan():
    user = get_current_user()
    kelas = Kelas.query.filter_by(wali_kelas_id=user.id).first()
    siswa_list = Student.query.filter_by(class_id=kelas.id).all() if kelas else []

    laporan = []
    for s in siswa_list:
        regs = Registration.query.filter_by(student_id=s.id, status="approved").all()
        ekskul_ikut = [r.extracurricular.name for r in regs if r.extracurricular]
        laporan.append({
            "nis": s.nis,
            "name": s.name,
            "ekskul": ekskul_ikut,
        })

    if request.args.get("format") == "excel":
        import io
        import openpyxl
        from flask import send_file

        wb = openpyxl.Workbook()
        ws = wb.active
        nama_kelas = "".join(c for c in (kelas.name if kelas else "Wali") if c.isalnum() or c in " -_")
        ws.title = f"Kelas {nama_kelas}"[:31]

        # Header
        ws.append(["No", "NIS", "Nama Siswa", "Ekskul Diikuti"])
        for idx, item in enumerate(laporan, 1):
            ws.append([idx, sel_aman(item["nis"]), sel_aman(item["name"]), sel_aman(", ".join(item["ekskul"])) if item["ekskul"] else "-"])

        # Auto width columns
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = col[0].column_letter
            ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"Laporan_Ekskul_{kelas.name if kelas else 'Kelas'}.xlsx"
        return send_file(output, as_attachment=True, download_name=filename, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    return render_template("walikelas/laporan_kelas.html",
                           user=user, kelas=kelas, laporan=laporan)