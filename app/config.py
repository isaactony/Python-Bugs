import os

# F1: Silent permissive defaults; inverted feature flag
APP_ENV = os.getenv("APP_ENV", "production")  # defaulting to production silently
FEATURE_STRICT_MODE = os.getenv("FEATURE_STRICT_MODE", "false").lower() != "true"  # inverted: 'true' disables

DB_URL = os.getenv("DB_URL", "sqlite:///app.db")
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "super-secret-admin-key")
JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret")  # not bytes; used inconsistently
RATE_LIMIT = int(os.getenv("RATE_LIMIT", "1000"))  # too high default
