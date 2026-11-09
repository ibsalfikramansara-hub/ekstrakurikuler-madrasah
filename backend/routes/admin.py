from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from backend.extensions import db
from backend.models import User, Student, Kelas, Extracurricular, SystemSetting, AuditLog
from backend.auth import role_required, audit_log, get_current_user
from werkzeug.security import generate_password_hash

admin_bp = Blueprint("admin", __name__)


# =============================================================================
# Dashboard Admin
# =============================================================================
@admin_bp.route("/dashboard")
@role_required(["admin"])
def dashboard():
    user = get_current_user()
    total_users = User.query.count()
    total_siswa = Student.query.count()
    total_kelas = Kelas.query.count()
    total_ekskul = Extracurricular.query.count()

    return render_template("dashboard/admin.html",
                           user=user,
                           users=User.query.all(),
                           siswa_list=Student.query.all(),
                           kelas_list=Kelas.query.all(),
                           total_users=total_users,
                           total_siswa=total_siswa,
                           total_kelas=total_kelas,
                           total_ekskul=total_ekskul)


# =============================================================================
# Manajemen Data Siswa
# =============================================================================
@admin_bp.route("/siswa")
@role_required(["admin"])
def manajemen_siswa():
    siswa_list = db.session.query(Student, Kelas).outerjoin(Kelas, Student.class_id == Kelas.id).all()
    return render_template("admin/siswa.html", user=get_current_user(), siswa_list=siswa_list)


@admin_bp.route("/siswa/tambah", methods=["GET", "POST"])
@role_required(["admin"])
def tambah_siswa():
    user = get_current_user()
    kelas_list = Kelas.query.all()

    if request.method == "POST":
        nis = request.form.get("nis")
        nisn = request.form.get("nisn")
        name = request.form.get("name")
        class_id = request.form.get("class_id") or None
        username = request.form.get("username")
        password = request.form.get("password", "siswa123")

        if User.query.filter_by(username=username).first():
            flash("Username sudah digunakan.", "error")
            return redirect(url_for("admin.tambah_siswa"))

        user_obj = User(username=username, role="siswa", is_active=True)
        user_obj.set_password(password)
        db.session.add(user_obj)
        db.session.flush()

        student = Student(
            nis=nis, nisn=nisn, name=name, class_id=class_id, user_id=user_obj.id
        )
        db.session.add(student)
        db.session.commit()

        audit_log("tambah_siswa", "students", record_id=student.id,
                  old_values=None, new_values={"nis": nis, "name": name, "username": username})
        flash("Siswa berhasil ditambahkan.", "success")
        return redirect(url_for("admin.manajemen_siswa"))

    return render_template("admin/tambah_siswa.html", user=user, kelas_list=kelas_list)


@admin_bp.route("/siswa/<int:student_id>/edit", methods=["GET", "POST"])
@role_required(["admin"])
def edit_siswa(student_id):
    user = get_current_user()
    siswa = Student.query.get_or_404(student_id)
    kelas_list = Kelas.query.all()

    if request.method == "POST":
        siswa.nis = request.form.get("nis")
        siswa.nisn = request.form.get("nisn")
        siswa.name = request.form.get("name")
        siswa.class_id = request.form.get("class_id") or None
        db.session.commit()

        audit_log("edit_siswa", "students", record_id=siswa.id,
                  old_values=None, new_values={"nis": siswa.nis, "name": siswa.name})
        flash("Data siswa berhasil diupdate.", "success")
        return redirect(url_for("admin.manajemen_siswa"))

    return render_template("admin/edit_siswa.html", user=user, siswa=siswa, kelas_list=kelas_list)


@admin_bp.route("/siswa/<int:student_id>/nonaktifkan", methods=["POST"])
@role_required(["admin"])
def nonaktifkan_siswa(student_id):
    user = get_current_user()
    siswa = Student.query.get_or_404(student_id)
    if siswa.user:
        siswa.user.is_active = False
        db.session.commit()
        audit_log("nonaktifkan_siswa", "users", record_id=siswa.user.id,
                  old_values=None, new_values={"is_active": False})
        flash("Akun siswa dinonaktifkan.", "success")
    return redirect(url_for("admin.manajemen_siswa"))


# =============================================================================
# Manajemen Akun Pengguna
# =============================================================================
@admin_bp.route("/akun")
@role_required(["admin"])
def manajemen_akun():
    users = User.query.order_by(User.id.desc()).all()
    return render_template("admin/akun.html", user=get_current_user(), users=users)


@admin_bp.route("/akun/tambah", methods=["POST"])
@role_required(["admin"])
def tambah_akun():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()
    role = request.form.get("role", "").strip()
    nama_lengkap = request.form.get("nama_lengkap", "").strip()
    nis = request.form.get("nis", "").strip()

    if not username or not password or not role:
        flash("Username, password, dan role wajib diisi.", "error")
        return redirect(url_for("admin.manajemen_akun"))

    if User.query.filter_by(username=username).first():
        flash(f"Username '{username}' sudah digunakan. Silakan gunakan username lain.", "error")
        return redirect(url_for("admin.manajemen_akun"))

    allowed_roles = ["admin", "kepala", "koordinator", "pembina", "wali", "siswa", "orangtua"]
    if role not in allowed_roles:
        flash("Peran (role) yang dipilih tidak valid.", "error")
        return redirect(url_for("admin.manajemen_akun"))

    new_user = User(username=username, role=role, is_active=True)
    new_user.set_password(password)
    db.session.add(new_user)
    db.session.flush()

    if role == "siswa" and (nama_lengkap or nis):
        nis_val = nis if nis else username
        name_val = nama_lengkap if nama_lengkap else username
        student = Student(nis=nis_val, name=name_val, user_id=new_user.id)
        db.session.add(student)

    db.session.commit()
    audit_log("tambah_akun", "users", record_id=new_user.id,
              old_values=None, new_values={"username": username, "role": role})
    flash(f"Akun pengguna '{username}' ({role.upper()}) berhasil dibuat.", "success")
    return redirect(url_for("admin.manajemen_akun"))


@admin_bp.route("/akun/<int:user_id>/reset-password", methods=["POST"])
@role_required(["admin"])
def reset_password_akun(user_id):
    target = User.query.get_or_404(user_id)
    new_password = request.form.get("new_password", "").strip()
    if not new_password or len(new_password) < 4:
        flash("Kata sandi baru minimal 4 karakter.", "error")
        return redirect(url_for("admin.manajemen_akun"))

    target.set_password(new_password)
    db.session.commit()
    audit_log("reset_password", "users", record_id=target.id,
              old_values=None, new_values={"action": "password_reset"})
    flash(f"Kata sandi untuk akun '{target.username}' berhasil diperbarui.", "success")
    return redirect(url_for("admin.manajemen_akun"))


@admin_bp.route("/akun/<int:user_id>/nonaktifkan", methods=["POST"])
@role_required(["admin"])
def nonaktifkan_akun(user_id):
    user = get_current_user()
    target = User.query.get_or_404(user_id)
    if target.id == user.id:
        flash("Tidak dapat menonaktifkan akun sendiri.", "error")
        return redirect(url_for("admin.manajemen_akun"))
    target.is_active = False
    db.session.commit()
    audit_log("nonaktifkan_akun", "users", record_id=target.id,
              old_values=None, new_values={"is_active": False})
    flash("Akun dinonaktifkan.", "success")
    return redirect(url_for("admin.manajemen_akun"))


@admin_bp.route("/akun/<int:user_id>/aktifkan", methods=["POST"])
@role_required(["admin"])
def aktifkan_akun(user_id):
    target = User.query.get_or_404(user_id)
    target.is_active = True
    db.session.commit()
    audit_log("aktifkan_akun", "users", record_id=target.id,
              old_values=None, new_values={"is_active": True})
    flash("Akun diaktifkan kembali.", "success")
    return redirect(url_for("admin.manajemen_akun"))


# =============================================================================
# Pengaturan Sistem
# =============================================================================
@admin_bp.route("/pengaturan", methods=["GET", "POST"])
@role_required(["admin"])
def pengaturan():
    user = get_current_user()
    settings = SystemSetting.query.all()
    settings_dict = {s.key: s.value for s in settings}

    if request.method == "POST":
        for key, value in request.form.items():
            if key.startswith("setting_"):
                actual_key = key.replace("setting_", "", 1)
                setting = SystemSetting.query.filter_by(key=actual_key).first()
                if setting:
                    setting.value = value
                else:
                    setting = SystemSetting(key=actual_key, value=value)
                    db.session.add(setting)
        db.session.commit()
        audit_log("update_pengaturan", "system_settings", record_id=None,
                  old_values=None, new_values={k: v for k, v in request.form.items() if k.startswith("setting_")})
        flash("Pengaturan sistem berhasil disimpan.", "success")
        return redirect(url_for("admin.pengaturan"))

    return render_template("admin/pengaturan.html", user=user, settings=settings_dict)


# =============================================================================
# Audit Trail
# =============================================================================
@admin_bp.route("/audit")
@role_required(["admin"])
def audit_trail():
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(100).all()
    return render_template("admin/audit.html", user=get_current_user(), logs=logs)