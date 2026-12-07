"""
WSGI Entry Point untuk Gunicorn, Vercel, Docker & Production Server.
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app import create_app
from backend.bootstrap import init_database

app = create_app()
init_database(app)

if __name__ == "__main__":
    app.run()
