"""
Sistem Manajemen Kegiatan Ekstrakurikuler Madrasah
Aplikasi Flask dengan PostgreSQL, SQLAlchemy, Flask-Login, RBAC, dan Audit Trail.
"""

import os
import sys
from pathlib import Path

# Pastikan direktori root proyek selalu ada di sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from dotenv import load_dotenv
load_dotenv()

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash, send_from_directory
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_migrate import Migrate

from backend.config import active_config
from backend.extensions import db, login_manager, csrf, cors
from backend.models import User, AuditLog
from backend.auth import (
    audit_log, role_required, get_current_user,
    pembina_owns_ekskul, wali_can_access_student, orangtua_can_access_student,
    require_session_open, get_client_ip
)

# Import blueprints
from backend.routes.auth import auth_bp
from backend.routes.siswa import siswa_bp
from backend.routes.pembina import pembina_bp
from backend.routes.koordinator import koordinator_bp
from backend.routes.walikelas import walikelas_bp
from backend.routes.admin import admin_bp
from backend.routes.kepala import kepala_bp
from backend.routes.orangtua import orangtua_bp


def create_app(config_name=None):
    app = Flask(__name__, template_folder="templates", static_folder="static")

    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    app.config.from_object(active_config)

    # Inisialisasi extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    cors.init_app(app)
    migrate = Migrate(app, db)

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(siswa_bp, url_prefix="/siswa")
    app.register_blueprint(pembina_bp, url_prefix="/pembina")
    app.register_blueprint(koordinator_bp, url_prefix="/koordinator")
    app.register_blueprint(walikelas_bp, url_prefix="/wali")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(kepala_bp, url_prefix="/kepala")
    app.register_blueprint(orangtua_bp, url_prefix="/orangtua")

    # =========================================================================
    # Root route - redirect ke login atau dashboard berdasarkan session
    # =========================================================================
    @app.route("/")
    def index():
        if "user_id" in session:
            user = User.query.get(session["user_id"])
            if user and user.is_active:
                return redirect(url_for("dashboard_by_role", role=user.role))
        return redirect(url_for("auth.login"))

    # =========================================================================
    # Dashboard router berdasarkan role
    # =========================================================================
    @app.route("/dashboard/<role>")
    def dashboard_by_role(role):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        user = User.query.get(session["user_id"])
        if not user or not user.is_active:
            session.clear()
            return redirect(url_for("auth.login"))
        if user.role != role:
            flash("Role tidak sesuai dengan akun Anda.", "error")
            return redirect(url_for("auth.login"))

        # Mapping role ke endpoint dashboard blueprint
        role_map = {
            "admin": "admin.dashboard",
            "siswa": "siswa.dashboard",
            "pembina": "pembina.dashboard",
            "koordinator": "koordinator.dashboard",
            "wali": "walikelas.dashboard",
            "kepala": "kepala.dashboard",
            "orangtua": "orangtua.dashboard",
        }
        target_endpoint = role_map.get(role)
        if target_endpoint:
            return redirect(url_for(target_endpoint))

        flash("Role tidak dikenali.", "error")
        return redirect(url_for("auth.login"))

    # =========================================================================
    # Serve file upload (materi)
    # =========================================================================
    @app.route("/uploads/<path:filename>")
    @login_required
    def uploaded_file(filename):
        from backend.models import Material
        material = Material.query.filter_by(file_path=filename).first()
        if not material:
            flash("File tidak ditemukan.", "error")
            return redirect(url_for("index"))
        # Cek hak akses: hanya anggota ekskul atau pembina/koordinator
        # (sederhana: semua user yang login bisa download, bisa diperketat)
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename, as_attachment=True)

    # =========================================================================
    # Health check
    # =========================================================================
    @app.route("/health")
    def health():
        return jsonify({"status": "ok", "service": "ekskul-madrasah"}), 200

    # =========================================================================
    # Error handlers
    # =========================================================================
    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    # Context processor untuk memudahkan template
    @app.context_processor
    def inject_user():
        from backend.models import Registration, Student, Extracurricular
        user = None
        if "user_id" in session:
            user = User.query.get(session["user_id"])
        return dict(
            current_user_obj=user,
            app_name="Ekstrakurikuler Madrasah",
            Registration=Registration,
            Student=Student,
            Extracurricular=Extracurricular
        )

    return app


app = create_app()

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=app.config.get("DEBUG", True), host="0.0.0.0", port=int(os.getenv("PORT", "5000")))