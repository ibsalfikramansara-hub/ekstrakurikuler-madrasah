from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from datetime import datetime, timedelta
from flask import current_app
from backend.extensions import db
from backend.models import User, Student, LoginAttempt
from backend.auth import audit_log, get_client_ip, sidik_sandi
from backend.utils import SANDI_BAWAAN, cek_username, cek_sandi, teks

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

        kunci = f"{username.lower()[:100]}|{get_client_ip()}"
        batas = datetime.utcnow() - timedelta(minutes=15)
        if LoginAttempt.query.filter(LoginAttempt.kunci == kunci, LoginAttempt.created_at > batas).count() >= 5:
            flash("Terlalu banyak percobaan gagal. Coba lagi dalam 15 menit.", "error")
            return render_template("login.html"), 429

        user = User.query.filter_by(username=username).first()
        if not user:  # siswa boleh masuk memakai NIS
            siswa = Student.query.filter_by(nis=username).first()
            user = siswa.user if siswa else None

        if not user or not user.check_password(password):
            db.session.add(LoginAttempt(kunci=kunci))
            db.session.commit()
            audit_log("login_failed", "users", record_id=None,
                      old_values=None, new_values={"username": username, "role": role})
            flash("Username/NIS atau kata sandi salah.", "error")
            return render_template("login.html"), 401

        if current_app.config.get("PRODUCTION") and password.lower() in SANDI_BAWAAN:
            flash("Kata sandi bawaan sudah tidak berlaku. Minta admin menyetel ulang.", "error")
            return render_template("login.html"), 401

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
        session["sidik"] = sidik_sandi(user)
        session.permanent = bool(request.form.get("remember"))
        LoginAttempt.query.filter_by(kunci=kunci).delete()
        db.session.commit()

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
    session.clear()
    flash("Anda telah keluar dari sistem.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Halaman pendaftaran akun baru (untuk siswa baru / calon pendaftar)."""
    if request.method == "POST":
        username = teks(request.form, "username", 100)
        password = request.form.get("password", "")
        role = request.form.get("role", "siswa")
        nis = teks(request.form, "nis", 50)
        name = teks(request.form, "name")

        galat = None
        if role not in ("siswa", "orangtua"):
            galat = "Pendaftaran mandiri hanya untuk siswa dan orang tua."
        elif not username or not password or not name:
            galat = "Semua field wajib harus diisi."
        elif cek_username(username) or cek_sandi(password):
            galat = cek_username(username) or cek_sandi(password)
        elif User.query.filter_by(username=username).first():
            galat = "Username sudah digunakan."
        elif role == "siswa" and not nis:
            galat = "NIS wajib diisi untuk siswa."
        elif role == "siswa" and Student.query.filter_by(nis=nis).first():
            galat = "NIS sudah terdaftar. Hubungi admin untuk mendapatkan akun."
        if galat:
            flash(galat, "error")
            return render_template("auth/register.html"), 400

        user = User(username=username, role=role, is_active=True)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        if role == "siswa":
            db.session.add(Student(nis=nis, name=name, user_id=user.id))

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