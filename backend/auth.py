from functools import wraps
from flask import session, redirect, url_for, request, jsonify, flash, current_app
from backend.extensions import db
from backend.models import User, AuditLog
import json


def get_client_ip():
    if request.headers.getlist("X-Forwarded-For"):
        return request.headers.getlist("X-Forwarded-For")[0]
    return request.remote_addr


def audit_log(action, table_name, record_id=None, old_values=None, new_values=None):
    """Tulis catatan audit trail."""
    if not current_app.config.get("AUDIT_ENABLED", True):
        return
    try:
        from flask import session as flask_session
        user_id = flask_session.get("user_id")
        log = AuditLog(
            user_id=user_id,
            action=action,
            table_name=table_name,
            record_id=record_id,
            old_values=json.dumps(old_values, default=str) if old_values else None,
            new_values=json.dumps(new_values, default=str) if new_values else None,
            ip_address=get_client_ip(),
        )
        db.session.add(log)
        db.session.commit()
    except Exception:
        db.session.rollback()


def role_required(allowed_roles):
    """Decorator untuk RBAC - hanya role yang diizinkan yang bisa mengakses."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from flask import session as flask_session
            if "user_id" not in flask_session:
                if request.is_json or request.headers.get("Accept") == "application/json":
                    return jsonify({"error": "Unauthorized", "message": "Silakan login terlebih dahulu"}), 401
                return redirect(url_for("auth.login"))
            user = User.query.get(flask_session["user_id"])
            if not user or not user.is_active:
                flask_session.clear()
                if request.is_json or request.headers.get("Accept") == "application/json":
                    return jsonify({"error": "Forbidden", "message": "Akun tidak aktif atau tidak valid"}), 403
                return redirect(url_for("auth.login"))
            if user.role not in allowed_roles:
                if request.is_json or request.headers.get("Accept") == "application/json":
                    return jsonify({"error": "Forbidden", "message": "Anda tidak memiliki akses ke halaman ini"}), 403
                flash("Anda tidak memiliki akses ke halaman ini.", "error")
                return redirect(url_for("auth.login"))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def pembina_owns_ekskul(pembina_user, ekskul_id):
    """Validasi: pembina hanya bisa mengelola ekskul yang diampunya."""
    from backend.models import Extracurricular
    ekskul = Extracurricular.query.get(ekskul_id)
    if not ekskul:
        return False
    return ekskul.supervisor_id == pembina_user.id


def wali_can_access_student(wali_user, student_id):
    """Validasi: wali kelas hanya bisa mengakses siswa di kelasnya."""
    from backend.models import Student, Kelas
    student = Student.query.get(student_id)
    if not student or not student.class_id:
        return False
    kelas = Kelas.query.get(student.class_id)
    if not kelas or kelas.wali_kelas_id != wali_user.id:
        return False
    return True


def orangtua_can_access_student(ortu_user, student_id):
    """Validasi: orang tua hanya bisa mengakses anaknya."""
    from backend.models import Parent
    parent = Parent.query.filter_by(user_id=ortu_user.id, student_id=student_id).first()
    return parent is not None


def get_current_user():
    """Ambil user yang sedang login dari session."""
    from flask import session as flask_session
    if "user_id" not in flask_session:
        return None
    return User.query.get(flask_session["user_id"])


def require_session_open(session_id):
    """Validasi: sesi harus dalam status 'dibuka' untuk absensi/materi/capaian."""
    from backend.models import Session as Sesi
    sesi = Sesi.query.get(session_id)
    if not sesi or sesi.status != "dibuka":
        return None, "Sesi belum dibuka atau sudah ditutup."
    return sesi, None