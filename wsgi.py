"""
WSGI Entry Point untuk Gunicorn, Vercel, Docker & Production Server.
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app import create_app
from backend.extensions import db
from backend.models import User
from backend.seed import seed_initial_data
from backend.backup_data import import_from_json

app = create_app()

with app.app_context():
    try:
        db.create_all()
        if not User.query.filter_by(username="admin").first():
            json_seed = ROOT_DIR / "initial_data.json"
            if json_seed.exists():
                import_from_json(str(json_seed), db)
            else:
                seed_initial_data(db)
    except Exception as e:
        app.logger.warning(f"WSGI startup init check: {e}")

if __name__ == "__main__":
    app.run()

