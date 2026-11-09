import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

def is_running_on_vercel():
    return os.getenv("VERCEL") == "1" or "VERCEL" in os.environ

def get_database_uri():
    raw_uri = os.getenv("DATABASE_URL")

    # Jika berjalan di lingkungan Vercel Serverless
    if is_running_on_vercel():
        if not raw_uri or raw_uri.startswith("sqlite"):
            return "sqlite:////tmp/ekskul.db"
        # Kompatibilitas PostgreSQL Neon/Supabase di Vercel
        if raw_uri.startswith("postgres://"):
            raw_uri = raw_uri.replace("postgres://", "postgresql://", 1)
        return raw_uri

    # Lingkungan Lokal
    if not raw_uri:
        return "sqlite:///ekskul.db"

    if raw_uri.startswith("postgres://"):
        raw_uri = raw_uri.replace("postgres://", "postgresql://", 1)

    return raw_uri

def get_upload_folder():
    if is_running_on_vercel():
        folder = "/tmp/uploads"
    else:
        folder = os.getenv("UPLOAD_FOLDER", "backend/static/uploads")
    try:
        os.makedirs(folder, exist_ok=True)
    except Exception:
        pass
    return folder


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "ekskul-madrasah-secret-key-prod-2026")
    SQLALCHEMY_DATABASE_URI = get_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    SESSION_TYPE = os.getenv("SESSION_TYPE", "filesystem")
    PERMANENT_SESSION_LIFETIME = int(os.getenv("PERMANENT_SESSION_LIFETIME", "86400"))
    UPLOAD_FOLDER = get_upload_folder()
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", "16777216"))
    AUDIT_ENABLED = os.getenv("AUDIT_ENABLED", "True") == "True"

    # Flask-Login & Cookie Security
    REMEMBER_COOKIE_DURATION = 86400
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = False  # Kompatibel dengan proxy Vercel & HTTP/HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = False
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
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}

active_config = config_by_name.get(os.getenv("FLASK_ENV", "development"), DevelopmentConfig)
