# finance_app/settings/development.py
"""
Configuración para desarrollo local.
Usar con: DJANGO_SETTINGS_MODULE=finance_app.settings.development
"""
from .base import *

DEBUG = True
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-insecure-key-change-in-production")
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "[::1]"]

# SQLite para desarrollo rápido (sin necesidad de PostgreSQL)
_USE_SQLITE = os.environ.get("USE_SQLITE", "False") == "True"
if _USE_SQLITE:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME":   BASE_DIR / "db.sqlite3",
        }
    }

# Emails en consola
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Debug toolbar (opcional, instalar con: pip install django-debug-toolbar)
try:
    import debug_toolbar
    INSTALLED_APPS += ["debug_toolbar"]
    MIDDLEWARE.insert(1, "debug_toolbar.middleware.DebugToolbarMiddleware")
    INTERNAL_IPS = ["127.0.0.1"]
except ImportError:
    pass

# Logging detallado en desarrollo
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "colored": {
            "format": "[{levelname}] {asctime} {module}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class":     "logging.StreamHandler",
            "formatter": "colored",
        },
    },
    "root": {
        "handlers": ["console"],
        "level":    "DEBUG",
    },
    "loggers": {
        "django.db.backends": {
            "handlers": ["console"],
            "level":    os.environ.get("DB_LOG_LEVEL", "WARNING"),
        },
    },
}

# WhiteNoise en modo passthrough para desarrollo
STATICFILES_STORAGE = "whitenoise.storage.CompressedStaticFilesStorage"
