"""
Vercel Serverless Entry Point
Sistem Informasi Manajemen Ekstrakurikuler Madrasah
"""

import sys
import os
import shutil
from pathlib import Path

# Add project root to sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Tandai flag lingkungan VERCEL
os.environ["VERCEL"] = "1"

from backend.app import create_app
from backend.extensions import db
from backend.models import User
from backend.seed import seed_initial_data
from backend.backup_data import import_from_json

# Inisialisasi aplikasi Flask
app = create_app()

# Konfigurasi WhiteNoise untuk kompresi & penyajian static files (jika terpasang)
try:
    from whitenoise import WhiteNoise
    static_dir = str(ROOT_DIR / "backend" / "static")
    app.wsgi_app = WhiteNoise(app.wsgi_app, root=static_dir, prefix="static/")
except Exception:
    pass


# =============================================================================
# AUTO-STARTUP SEEDING & DATABASE INITIALIZATION
# =============================================================================
def init_serverless_database():
    with app.app_context():
        try:
            db_uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
            
            # Jika menggunakan SQLite di Vercel, pastikan database ada di /tmp/ekskul.db
            if "sqlite" in db_uri:
                tmp_db = Path("/tmp/ekskul.db")
                source_db = ROOT_DIR / "instance" / "ekskul.db"
                if not tmp_db.exists() and source_db.exists():
                    shutil.copy2(str(source_db), str(tmp_db))

            # Buat seluruh skema tabel jika belum ada
            db.create_all()

            # Periksa dan isi data awal jika akun admin belum tersedia
            admin = User.query.filter_by(username="admin").first()
            if not admin:
                json_seed = ROOT_DIR / "initial_data.json"
                if json_seed.exists():
                    import_from_json(str(json_seed), db)
                else:
                    seed_initial_data(db)
        except Exception as e:
            app.logger.warning(f"Inisialisasi startup Vercel: {e}")


# Jalankan inisialisasi saat instance serverless dimuat
init_serverless_database()

