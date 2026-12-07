from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from backend.extensions import db
from backend.models import User, Extracurricular, Registration, Session, Attendance, Achievement, Student, Kelas
from backend.auth import role_required, audit_log, get_current_user
from sqlalchemy import func
from backend.models import SystemSetting
from backend.utils import sel_aman

kepala_bp = Blueprint("kepala", __name__)


# =============================================================================
# Dashboard Monitoring Kepala Madrasah
# =============================================================================
@kepala_bp.route("/dashboard")
@role_required(["kepala"])
def dashboard():
    user = get_current_user()

    # Statistik umum
    total_ekskul = Extracurricular.query.filter_by(is_active=True).count()
    total_siswa = Student.query.count()
    total_terdaftar = Registration.query.filter_by(status="approved").count()
    total_sesi = Session.query.count()

    # Partisipasi per ekskul (untuk grafik)
    partisipasi = db.session.query(
        Extracurricular.name,
        func.count(Registration.id).label("jumlah")
    ).outerjoin(Registration, (Registration.extracurricular_id == Extracurricular.id) & (Registration.status == "approved"))\
     .group_by(Extracurricular.id, Extracurricular.name)\
     .order_by(func.count(Registration.id).desc())\
     .all()

    # Statistik kehadiran
    kehadiran_stats = db.session.query(
        Attendance.status,
        func.count(Attendance.id).label("jumlah")
    ).group_by(Attendance.status).all()

    # Capaian rata-rata per ekskul
    capaian_stats = db.session.query(
        Extracurricular.name,
        func.avg(Achievement.score).label("rata_rata")
    ).join(Session, Achievement.session_id == Session.id)\
     .join(Extracurricular, Session.extracurricular_id == Extracurricular.id)\
     .group_by(Extracurricular.id, Extracurricular.name)\
     .all()

    return render_template("dashboard/kepala.html",
                           user=user,
                           total_ekskul=total_ekskul,
                           total_siswa=total_siswa,
                           total_terdaftar=total_terdaftar,
                           total_sesi=total_sesi,
                           partisipasi=partisipasi,
                           kehadiran_stats=kehadiran_stats,
                           capaian_stats=capaian_stats)


# =============================================================================
# Laporan
# =============================================================================
@kepala_bp.route("/laporan")
@role_required(["kepala"])
def laporan():
    user = get_current_user()
    ekskul_list = Extracurricular.query.all()
    total_ekskul = Extracurricular.query.filter_by(is_active=True).count()
    total_terdaftar = Registration.query.filter_by(status="approved").count()
    total_sesi = Session.query.count()

    if request.args.get("format") == "excel":
        import io
        import openpyxl
        from flask import send_file

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Laporan Madrasah"

        # Metadata
        ws.append(["LAPORAN EKSTRAKURIKULER MADRASAH"])
        semester = SystemSetting.query.filter_by(key="semester").first()
        ws.append(["Semester", sel_aman(semester.value) if semester else "-"])
        ws.append(["Total Ekskul Aktif", total_ekskul])
        ws.append(["Total Siswa Terdaftar", total_terdaftar])
        ws.append(["Total Sesi Kegiatan", total_sesi])
        ws.append([])  # empty row
        ws.append(["No", "Nama Ekstrakurikuler", "Jumlah Peserta (Approved)", "Kategori", "Kuota"])

        for idx, ekskul in enumerate(ekskul_list, 1):
            count = ekskul.current_count("approved")
            ws.append([idx, sel_aman(ekskul.name), count, sel_aman(ekskul.category or "-"), ekskul.quota])

        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = col[0].column_letter
            ws.column_dimensions[col_letter].width = max(max_len + 3, 15)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = "Laporan_Ekstrakurikuler_Kepala_Madrasah.xlsx"
        return send_file(output, as_attachment=True, download_name=filename, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    return render_template("kepala/laporan.html",
                           user=user,
                           ekskul_list=ekskul_list,
                           total_ekskul=total_ekskul,
                           total_terdaftar=total_terdaftar,
                           total_sesi=total_sesi)