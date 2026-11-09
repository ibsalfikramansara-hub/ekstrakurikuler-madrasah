from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from flask_login import login_user, logout_user
from backend.extensions import db
from backend.models import User
from backend.auth import audit_log, get_client_ip

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    # Jika sudah login, redirect ke dashboard
    if "user_id" in session:
        user = User.query.get(session["user_id"])
        if user and user.is_active:
            return redirect(url_for("dashboard_by_role", role=user.role))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "")

        if not username or not password or not role:
            flash("Username/NIS, kata sandi, dan role harus diisi.", "error")
            return render_template("login.html")

        user = User.query.filter_by(username=username).first()

        if not user or not user.check_password(password):
            audit_log("login_failed", "users", record_id=None,
                      old_values=None, new_values={"username": username, "role": role})
            flash("Username/NIS atau kata sandi salah.", "error")
            return render_template("login.html")

        if user.role != role:
            audit_log("login_role_mismatch", "users", record_id=user.id,
                      old_values=None, new_values={"expected": user.role, "provided": role})
            flash(f"Role tidak sesuai. Anda login sebagai {role}, tetapi akun Anda adalah {user.role}. Silakan pilih role yang benar.", "error")
            return render_template("login.html")

        if not user.is_active:
            flash("Akun Anda telah dinonaktifkan. Hubungi admin.", "error")
            return render_template("login.html")

        # Berhasil login
        session.clear()
        session["user_id"] = user.id
        session["user_role"] = user.role
        session["username"] = user.username
        session.permanent = True
        remember = bool(request.form.get("remember"))
        login_user(user, remember=remember)

        audit_log("login", "users", record_id=user.id,
                  old_values=None, new_values={"role": user.role, "ip": get_client_ip()})

        flash(f"Selamat datang, {user.username}!", "success")
        return redirect(url_for("dashboard_by_role", role=user.role))

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    user_id = session.get("user_id")
    if user_id:
        audit_log("logout", "users", record_id=user_id)
    logout_user()
    session.clear()
    flash("Anda telah keluar dari sistem.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Halaman pendaftaran akun baru (untuk siswa baru / calon pendaftar)."""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "siswa")
        nis = request.form.get("nis", "").strip()
        name = request.form.get("name", "").strip()

        if not username or not password or not name:
            flash("Semua field wajib harus diisi.", "error")
            return render_template("auth/register.html")

        if User.query.filter_by(username=username).first():
            flash("Username sudah digunakan.", "error")
            return render_template("auth/register.html")

        user = User(username=username, role=role, is_active=True)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        # Jika siswa, buat record student
        if role == "siswa" and nis:
            from backend.models import Student
            student = Student(nis=nis, name=name, user_id=user.id)
            db.session.add(student)

        db.session.commit()
        audit_log("register", "users", record_id=user.id,
                  old_values=None, new_values={"role": role, "nis": nis})

        flash("Akun berhasil dibuat. Silakan login.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_bp.route("/check-session")
def check_session():
    """Endpoint untuk cek apakah user masih login (digunakan frontend JS)."""
    if "user_id" in session:
        user = User.query.get(session["user_id"])
        if user and user.is_active:
            return jsonify({"authenticated": True, "user": {
                "id": user.id,
                "username": user.username,
                "role": user.role,
            }})
    return jsonify({"authenticated": False}), 401