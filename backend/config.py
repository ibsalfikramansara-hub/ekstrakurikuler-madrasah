import os
import hashlib
import secrets
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

def is_running_on_vercel():
    return os.getenv("VERCEL") == "1" or "VERCEL" in os.environ

def is_production():
    return is_running_on_vercel() or os.getenv("FLASK_ENV") == "production"

def _driver_postgres(uri):
    # SQLAlchemy 2.1 memakai psycopg 3 secara bawaan; proyek ini memakai psycopg2.
    for awalan in ("postgres://", "postgresql://"):
        if uri.startswith(awalan):
            return "postgresql+psycopg2://" + uri[len(awalan):]
    return uri

def get_database_uri():
    raw_uri = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL")

    # Jika berjalan di lingkungan Vercel Serverless
    if is_running_on_vercel():
        if not raw_uri or raw_uri.startswith("sqlite"):
            return "sqlite:////tmp/ekskul.db"
        return _driver_postgres(raw_uri)

    # Lingkungan Lokal
    if not raw_uri:
        return "sqlite:///ekskul.db"

    return _driver_postgres(raw_uri)

def get_secret_key():
    """SECRET_KEY dari env; nilai contoh yang pernah dipublikasikan ditolak."""
    key = os.getenv("SECRET_KEY", "")
    if key and not key.startswith("ekskul-madrasah-secret") and len(key) >= 16:
        return key
    # Turunkan dari URL database (rahasia dan stabil antar instance)
    db_url = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or ""
    if db_url.startswith("postgres"):
        return hashlib.sha256(("sesi:" + db_url).encode()).hexdigest()
    return secrets.token_hex(32)

def get_upload_folder():
    if is_running_on_vercel():
        folder = "/tmp/uploads"
    else:
        folder = str(BASE_DIR / os.getenv("UPLOAD_FOLDER", "backend/static/uploads"))
    try:
        os.makedirs(folder, exist_ok=True)
    except Exception:
        pass
    return folder


class Config:
    SECRET_KEY = get_secret_key()
    PRODUCTION = is_production()
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    SQLALCHEMY_DATABASE_URI = get_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    SESSION_TYPE = os.getenv("SESSION_TYPE", "filesystem")
    PERMANENT_SESSION_LIFETIME = int(os.getenv("PERMANENT_SESSION_LIFETIME", str(30 * 86400)))  # "Ingat saya"
    UPLOAD_FOLDER = get_upload_folder()
    MAX_CONTENT_LENGTH = min(int(os.getenv("MAX_CONTENT_LENGTH", "4194304")), 4194304)  # batas body Vercel ±4,5 MB
    AUDIT_ENABLED = os.getenv("AUDIT_ENABLED", "true").lower() in ("true", "1", "yes")

    # Flask-Login & Cookie Security
    REMEMBER_COOKIE_DURATION = 86400
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = is_running_on_vercel()
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = is_running_on_vercel()  # HTTPS di Vercel
    SESSION_COOKIE_SAMESITE = "Lax"

    # CSRF & Proxy Configuration (Vercel & Cloudflare Tunnel)
    WTF_CSRF_SSL_STRICT = False
    WTF_CSRF_TIME_LIMIT = None
    WTF_CSRF_TRUSTED_ORIGINS = [
        "https://*.vercel.app",
        "https://*.trycloudflare.com",
        "http://localhost:5000",
        "http://127.0.0.1:5000",
        "http://localhost:3000",
    ]

    # Mail (opsional)
    MAIL_SERVER = os.getenv("MAIL_SERVER")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587")) if os.getenv("MAIL_PORT") else 587
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "True") == "True"
    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")


class DevelopmentConfig(Config):
    DEBUG = True
    FLASK_ENV = "development"


class ProductionConfig(Config):
    DEBUG = False
    FLASK_ENV = "production"


class TestingConfig(Config):
    TESTING = True
    PRODUCTION = False
    WTF_CSRF_ENABLED = False
    SECRET_KEY = "khusus-pengujian"
    SQLALCHEMY_ENGINE_OPTIONS = {}
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}

_default_env = "production" if is_running_on_vercel() else "development"
active_config = config_by_name.get(os.getenv("FLASK_ENV", _default_env), DevelopmentConfig)
