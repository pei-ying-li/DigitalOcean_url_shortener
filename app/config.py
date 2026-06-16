import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-in-prod")
    _db_url = os.environ.get("DATABASE_URL", "")
    print(f"[config] DATABASE_URL prefix: {_db_url[:30]!r}")
    SQLALCHEMY_DATABASE_URI = _db_url.replace("postgres://", "postgresql://", 1)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    REDIS_URL = os.environ.get("REDIS_URL")
    REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.environ.get("REDIS_PORT", 6379))
    REDIS_DB = int(os.environ.get("REDIS_DB", 0))
    REDIS_USERNAME = os.environ.get("REDIS_USERNAME")
    REDIS_PASSWORD = os.environ.get("REDIS_PASSWORD")
    REDIS_SSL = os.environ.get("REDIS_SSL", "false").lower() == "true"
    BASE_URL = os.environ.get("BASE_URL", "http://localhost:5000")
    CACHE_DEFAULT_TTL = int(os.environ.get("CACHE_DEFAULT_TTL", 3600))


class TestingConfig(Config):
    TESTING = True
    # Defaults to SQLite so tests run with zero infra; set TEST_DATABASE_URL for PostgreSQL
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL", "sqlite:///test.db")
    REDIS_HOST = os.environ.get("REDIS_HOST", "")
    REDIS_SSL = False
