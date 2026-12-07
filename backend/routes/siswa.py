from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify, current_app
from backend.extensions import db
from backend.models import User, Student, Extracurricular, Registration, Schedule, Session, Attendance, Material, Achievement
from backend.auth import role_required, audit_log, get_current_user
from backend.utils import HARI
from datetime import datetime

siswa_bp = Blueprint("siswa", __name__)


def get_siswa_profile(user):
    s = Student.query.filter_by(user_id=user.id).first()
    if not s and user.role == "siswa":
        # Buat profil siswa otomatis jika akun belum terhubung dengan data siswa
        s = Student(name=user.username.title(), nis=f"S{user.id:04d}", user_id=user.id)
        db.session.add(s)
        db.session.commit()
    return s


def susun_jadwal(registrations):
    hasil = []
    for reg in registrations:
        for s in Schedule.query.filter_by(extracurricular_id=reg.extracurricular_id).all():
            hasil.append({
                "ekskul": reg.extracurricular.name,
                "day": s.day_of_week,
                "start": s.start_time.strftime("%H:%M") if s.start_time else "-",
                "end": s.end_time.strftime("%H:%M") if s.end_time else "-",
                "location": s.location or "-",
            })
    return sorted(hasil, key=lambda j: (HARI.index(j["day"]) if j["day"] in HARI else 9, j["start"]))


# =============================================================================
# Dashboard Siswa
# =============================================================================
@siswa_bp.route("/dashboard")
@role_required(["siswa"])
def dashboard():
    user = get_current_user()
    siswa = get_siswa_profile(user)
    if not siswa:
        flash("Data profil siswa tidak ditemukan.", "error")
        return redirect(url_for("auth.login"))

    registrations = Registration.query.filter_by(student_id=siswa.id, status="approved").all()
    ekskul_list = [r.extracurricular for r in registrations]

    jadwal_list = susun_jadwal(registrations)

    attendances = Attendance.query.filter_by(student_id=siswa.id).order_by(Attendance.recorded_at.desc()).limit(10).all()
    achievements = Achievement.query.filter_by(student_id=siswa.id).order_by(Achievement.recorded_at.desc()).limit(5).all()

    return render_template("dashboard/siswa.html",
                           user=user, siswa=siswa,
                           ekskul_list=ekskul_list,
                           jadwal_list=jadwal_list,
                           attendances=attendances,
                           achievements=achievements)


# =============================================================================
# Daftar & Pendaftaran Ekskul
# =============================================================================
@siswa_bp.route("/ekskul")
@role_required(["siswa"])
def ekskul_list():
    user = get_current_user()
    siswa = get_siswa_profile(user)
    ekskul_list = Extracurricular.query.filter_by(is_active=True).all()

    reg_status = {}
    if siswa:
        for reg in Registration.query.filter_by(student_id=siswa.id).all():
            reg_status[reg.extracurricular_id] = reg.status

    return render_template("ekskul/list.html",
                           user=user, siswa=siswa,
                           ekskul_list=ekskul_list,
                           reg_status=reg_status)


@siswa_bp.route("/ekskul/<int:ekskul_id>/daftar", methods=["POST"])
@role_required(["siswa"])
def daftar_ekskul(ekskul_id):
    user = get_current_user()
    siswa = get_siswa_profile(user)
    if not siswa:
        return jsonify({"success": False, "message": "Profil siswa tidak ditemukan."}), 400

    ekskul = Extracurricular.query.get(ekskul_id)
    if not ekskul or not ekskul.is_active:
        return jsonify({"success": False, "message": "Ekskul tidak ditemukan."}), 404

    existing = Registration.query.filter_by(student_id=siswa.id, extracurricular_id=ekskul_id).first()
    if existing and existing.status != "rejected":
        return jsonify({"success": False, "message": "Anda sudah terdaftar di ekskul ini."}), 400

    penuh = ekskul.current_count("approved") >= ekskul.quota
    status = "waiting_list" if penuh else "approved"
    if existing:  # daftar ulang setelah ditolak
        reg = existing
        reg.status, reg.registered_at = status, datetime.utcnow()
        reg.approved_by = reg.approved_at = None
    else:
        reg = Registration(student_id=siswa.id, extracurricular_id=ekskul_id, status=status)
        db.session.add(reg)
    db.session.commit()

    audit_log("register_ekskul", "registrations", record_id=reg.id,
              old_values=None, new_values={"student_id": siswa.id, "ekskul_id": ekskul_id, "status": status})

    pesan = "Kuota penuh. Anda masuk daftar tunggu." if penuh else "Berhasil terdaftar di ekskul!"
    return jsonify({"success": True, "message": pesan, "status": status})


@siswa_bp.route("/ekskul/<int:ekskul_id>/batalkan", methods=["POST"])
@role_required(["siswa"])
def batalkan_pendaftaran(ekskul_id):
    user = get_current_user()
    siswa = get_siswa_profile(user)
    reg = Registration.query.filter_by(student_id=siswa.id, extracurricular_id=ekskul_id).first()
    if not reg or reg.status == "rejected":
        return jsonify({"success": False, "message": "Pendaftaran tidak ditemukan."}), 404

    db.session.delete(reg)
    db.session.commit()
    audit_log("batal_pendaftaran", "registrations", record_id=reg.id,
              old_values={"status": reg.status}, new_values=None)
    return jsonify({"success": True, "message": "Pendaftaran dibatalkan."})


# =============================================================================
# Jadwal Kegiatan
# =============================================================================
@siswa_bp.route("/jadwal")
@role_required(["siswa"])
def jadwal():
    user = get_current_user()
    siswa = get_siswa_profile(user)
    registrations = Registration.query.filter_by(student_id=siswa.id, status="approved").all()
    jadwal_list = susun_jadwal(registrations)
    return render_template("jadwal/list.html", user=user, siswa=siswa, jadwal_list=jadwal_list)


# =============================================================================
# Riwayat Absensi
# =============================================================================
@siswa_bp.route("/absensi")
@role_required(["siswa"])
def riwayat_absensi():
    user = get_current_user()
    siswa = get_siswa_profile(user)
    attendances = db.session.query(Attendance, Session, Extracurricular)\
        .join(Session, Attendance.session_id == Session.id)\
        .join(Extracurricular, Session.extracurricular_id == Extracurricular.id)\
        .filter(Attendance.student_id == siswa.id)\
        .order_by(Session.date.desc())\
        .all()
    return render_template("siswa/absensi.html", user=user, siswa=siswa, attendances=attendances)


# =============================================================================
# Materi
# =============================================================================
@siswa_bp.route("/materi")
@role_required(["siswa"])
def materi():
    user = get_current_user()
    siswa = get_siswa_profile(user)
    registrations = Registration.query.filter_by(student_id=siswa.id, status="approved").all() if siswa else []
    ekskul_ids = [r.extracurricular_id for r in registrations]
    materials = []
    if ekskul_ids:
        materials = db.session.query(Material, Session, Extracurricular)\
            .join(Session, Material.session_id == Session.id)\
            .join(Extracurricular, Session.extracurricular_id == Extracurricular.id)\
            .filter(Extracurricular.id.in_(ekskul_ids))\
            .order_by(Material.uploaded_at.desc())\
            .all()
    return render_template("siswa/materi.html", user=user, siswa=siswa, materials=materials)


# =============================================================================
# Capaian Saya
# =============================================================================
@siswa_bp.route("/capaian")
@role_required(["siswa"])
def capaian():
    user = get_current_user()
    siswa = get_siswa_profile(user)
    achievements = db.session.query(Achievement, Session, Extracurricular)\
        .outerjoin(Session, Achievement.session_id == Session.id)\
        .outerjoin(Extracurricular, Session.extracurricular_id == Extracurricular.id)\
        .filter(Achievement.student_id == siswa.id)\
        .order_by(Achievement.recorded_at.desc())\
        .all()
    return render_template("siswa/capaian.html", user=user, siswa=siswa, achievements=achievements)


# =============================================================================
# Profil Siswa
# =============================================================================
@siswa_bp.route("/profil")
@role_required(["siswa"])
def profil():
    user = get_current_user()
    siswa = get_siswa_profile(user)
    return render_template("profil/index.html", user=user, siswa=siswa)