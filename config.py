import os
import socket
from urllib.parse import urlparse
from datetime import timedelta
from dotenv import load_dotenv

# Load .env file
load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def _resolve_database_url():
    """Use cloud PostgreSQL if reachable within 2s, else fallback to local SQLite for offline/jammer mode."""
    local_sqlite = f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'crm.db')}"
    db_url = os.getenv("DATABASE_URL", local_sqlite)
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql://", 1)

    if db_url.startswith("postgresql"):
        try:
            parsed = urlparse(db_url)
            host = parsed.hostname
            port = parsed.port or 5432
            with socket.create_connection((host, port), timeout=2):
                return db_url
        except Exception:
            print("[NEXORA] Cloud DB unreachable (offline/jammer) -> Using local SQLite (instance/crm.db)")
            return local_sqlite
    return db_url


class Config:
    """Base application configuration."""
    SECRET_KEY = os.getenv("SECRET_KEY", "smart-crm-dev-fallback-key-928472910")
    
    # Database (auto-fallback to local SQLite if Supabase is unreachable)
    db_url = _resolve_database_url()
    SQLALCHEMY_DATABASE_URI = db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = (
        {
            "pool_pre_ping": True,
            "pool_recycle": 280,
            "pool_size": 5,
            "max_overflow": 10,
            "connect_args": {
                "connect_timeout": 10,
                "sslmode": "require",
            },
        }
        if db_url.startswith("postgresql")
        else {}
    )
    
    # Session & Cookies
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "False").lower() in ("true", "1", "t")
    PERMANENT_SESSION_LIFETIME = timedelta(seconds=int(os.getenv("PERMANENT_SESSION_LIFETIME", 86400)))
    
    # WTForms / CSRF
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None  # Valid for session lifetime
    
    # Rate Limiting
    RATELIMIT_DEFAULT = os.getenv("RATELIMIT_DEFAULT", "200 per day;50 per hour")
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_STRATEGY = "fixed-window"
    
    # AI Engine Keys
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

    # Email
    EMAIL_DEMO_MODE = os.getenv("EMAIL_DEMO_MODE", "True").lower() in ("true", "1", "t")

    # Razorpay Payment Gateway
    RAZORPAY_TEST_MODE = os.getenv("RAZORPAY_TEST_MODE", "True").lower() in ("true", "1", "t")
    RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "")
    RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "")
    RAZORPAY_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    TESTING = False


class TestingConfig(Config):
    """Testing configuration with in-memory SQLite and disabled CSRF for rapid testing."""
    DEBUG = False
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    RATELIMIT_ENABLED = False


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig
}
