from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from backend.extensions import db
from backend.models import User, Parent, Student, Registration, Attendance, Achievement, Extracurricular, Session
from backend.auth import role_required, audit_log, get_current_user, orangtua_can_access_student

orangtua_bp = Blueprint("orangtua", __name__)


# =============================================================================
# Dashboard Orang Tua
# =============================================================================
@orangtua_bp.route("/dashboard")
@role_required(["orangtua"])
def dashboard():
    user = get_current_user()
    parent = Parent.query.filter_by(user_id=user.id).first()
    siswa = parent.student if parent else None

    registrations = []
    attendances = []
    achievements = []

    if siswa:
        registrations = Registration.query.filter_by(student_id=siswa.id, status="approved").all()
        attendances = db.session.query(Attendance, Session, Extracurricular)\
            .join(Session, Attendance.session_id == Session.id)\
            .join(Extracurricular, Session.extracurricular_id == Extracurricular.id)\
            .filter(Attendance.student_id == siswa.id)\
            .order_by(Session.date.desc())\
            .limit(10).all()
        achievements = Achievement.query.filter_by(student_id=siswa.id).order_by(Achievement.recorded_at.desc()).limit(5).all()

    return render_template("dashboard/orangtua.html",
                           user=user, parent=parent, siswa=siswa,
                           registrations=registrations,
                           attendances=attendances,
                           achievements=achievements)


# =============================================================================
# Detail Anak
# =============================================================================
@orangtua_bp.route("/anak/<int:student_id>")
@role_required(["orangtua"])
def detail_anak(student_id):
    user = get_current_user()
    if not orangtua_can_access_student(user, student_id):
        flash("Anda tidak memiliki akses ke anak ini.", "error")
        return redirect(url_for("orangtua.dashboard"))

    siswa = Student.query.get_or_404(student_id)
    registrations = Registration.query.filter_by(student_id=siswa.id, status="approved").all()
    attendances = db.session.query(Attendance, Session, Extracurricular)\
        .join(Session, Attendance.session_id == Session.id)\
        .join(Extracurricular, Session.extracurricular_id == Extracurricular.id)\
        .filter(Attendance.student_id == siswa.id)\
        .order_by(Session.date.desc())\
        .all()
    achievements = Achievement.query.filter_by(student_id=siswa.id).order_by(Achievement.recorded_at.desc()).all()

    return render_template("orangtua/detail_anak.html",
                           user=user, siswa=siswa, registrations=registrations,
                           attendances=attendances, achievements=achievements)