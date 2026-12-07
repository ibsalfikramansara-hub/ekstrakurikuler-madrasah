"""
Vercel Serverless Entry Point
Sistem Informasi Manajemen Ekstrakurikuler Madrasah
"""

import sys
import os
from pathlib import Path

# Add project root to sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Tandai flag lingkungan VERCEL
os.environ["VERCEL"] = "1"

from backend.app import create_app
from backend.bootstrap import init_database

# Inisialisasi aplikasi Flask
app = create_app()

# Konfigurasi WhiteNoise untuk kompresi & penyajian static files (jika terpasang)
try:
    from whitenoise import WhiteNoise
    static_dir = str(ROOT_DIR / "backend" / "static")
    app.wsgi_app = WhiteNoise(app.wsgi_app, root=static_dir, prefix="static/")
except Exception:
    pass

# Jalankan inisialisasi saat instance serverless dimuat
init_database(app)
