"""Inisialisasi database saat aplikasi dimuat (Vercel / WSGI)."""

import os

from backend.extensions import db
from backend.models import User, SystemSetting
from backend.seed import seed_initial_data
from backend.utils import SANDI_BAWAAN, cek_sandi


def init_database(app):
    with app.app_context():
        try:
            db.create_all()
            if app.config.get("PRODUCTION"):
                _siapkan_admin(app)
            elif not User.query.filter_by(username="admin").first():
                seed_initial_data(db)
        except Exception as e:
            db.session.rollback()
            app.logger.warning(f"Inisialisasi database: {e}")


def _siapkan_admin(app):
    """
    Produksi tidak pernah diisi akun demo. Admin dibuat dari env ADMIN_PASSWORD;
    admin lama yang masih bersandi bawaan juga diganti dengan nilai tersebut.
    """
    sandi = os.getenv("ADMIN_PASSWORD", "")
    admin = User.query.filter_by(username="admin").first()
    if sandi and not cek_sandi(sandi):
        if not admin:
            admin = User(username="admin", role="admin", is_active=True)
            admin.set_password(sandi)
            db.session.add(admin)
        elif any(admin.check_password(s) for s in SANDI_BAWAAN):
            admin.set_password(sandi)
    elif not admin:
        app.logger.warning("Belum ada admin. Setel env ADMIN_PASSWORD (min. 8 karakter).")
    if not SystemSetting.query.filter_by(key="semester").first():
        db.session.add(SystemSetting(key="semester", value="Ganjil 2026/2027", description="Semester aktif"))
        db.session.add(SystemSetting(key="kategori_capaian", value="A,B,C,D,E", description="Skala penilaian capaian"))
    db.session.commit()
