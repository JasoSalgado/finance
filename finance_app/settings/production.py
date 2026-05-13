# finance_app/settings/production.py
"""
Configuración de producción.
Usar con: DJANGO_SETTINGS_MODULE=finance_app.settings.production

TODAS las variables sensibles deben venir de variables de entorno.
Nunca hardcodear valores aquí.
"""
from .base import *


# ─── Soporte DATABASE_URL (Railway / Heroku / Render) ────────
# Si existe DATABASE_URL, se usa directamente sin necesitar las
# variables POSTGRES_* individuales.
_DATABASE_URL = os.environ.get("DATABASE_URL", "")
if _DATABASE_URL:
    import re as _re
    _m = _re.match(
        r"postgres(?:ql)?://([^:]+):([^@]+)@([^:/]+):?([0-9]*)/(.+)", _DATABASE_URL
    )
    if _m:
        os.environ.setdefault("POSTGRES_USER",     _m.group(1))
        os.environ.setdefault("POSTGRES_PASSWORD", _m.group(2))
        os.environ.setdefault("POSTGRES_HOST",     _m.group(3))
        os.environ.setdefault("POSTGRES_PORT",     _m.group(4) or "5432")
        os.environ.setdefault("POSTGRES_DB",       _m.group(5).split("?")[0])

# ─── Validación de variables obligatorias ─────────────────────
_REQUIRED_ENV = [
    "DJANGO_SECRET_KEY",
    "POSTGRES_DB",
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "POSTGRES_HOST",
]

_missing = [var for var in _REQUIRED_ENV if not os.environ.get(var)]
if _missing:
    raise EnvironmentError(
        f"[Finance App] Variables de entorno requeridas no definidas: {', '.join(_missing)}\n"
        f"Revisa tu archivo .env o las variables del servidor."
    )

# ─── Core ─────────────────────────────────────────────────────
DEBUG       = False
SECRET_KEY  = os.environ["DJANGO_SECRET_KEY"]
# Railway genera el dominio después del primer deploy.
# Si no está definido aún, aceptar cualquier host temporalmente.
# Una vez tengas el dominio, añade DJANGO_ALLOWED_HOSTS en las variables.
_ALLOWED = os.environ.get("DJANGO_ALLOWED_HOSTS", "")
ALLOWED_HOSTS = _ALLOWED.split() if _ALLOWED else ["*"]

# ─── Seguridad HTTPS ──────────────────────────────────────────
SECURE_SSL_REDIRECT              = os.environ.get("SECURE_SSL_REDIRECT", "True") == "True"
SECURE_PROXY_SSL_HEADER          = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE            = True
SESSION_COOKIE_HTTPONLY          = True
SESSION_COOKIE_SAMESITE          = "Lax"
CSRF_COOKIE_SECURE               = True
CSRF_COOKIE_HTTPONLY             = True
CSRF_TRUSTED_ORIGINS             = os.environ.get("CSRF_TRUSTED_ORIGINS", "").split()
SECURE_HSTS_SECONDS              = 31_536_000   # 1 año
SECURE_HSTS_INCLUDE_SUBDOMAINS   = True
SECURE_HSTS_PRELOAD              = True
SECURE_BROWSER_XSS_FILTER        = True
SECURE_CONTENT_TYPE_NOSNIFF      = True
X_FRAME_OPTIONS                  = "DENY"
SECURE_REFERRER_POLICY           = "strict-origin-when-cross-origin"

# ─── Logging estructurado ─────────────────────────────────────
import logging.config

LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": "pythonjsonlogger.jsonlogger.JsonFormatter",
            "format": "%(asctime)s %(levelname)s %(name)s %(module)s %(message)s",
        },
        "verbose": {
            "format": "{levelname} {asctime} {name} {module} {process:d} {thread:d} {message}",
            "style": "{",
        },
    },
    "filters": {
        "require_debug_false": {"()": "django.utils.log.RequireDebugFalse"},
    },
    "handlers": {
        "console": {
            "class":     "logging.StreamHandler",
            "formatter": "verbose",
        },
        "app_file": {
            "class":       "logging.handlers.RotatingFileHandler",
            "filename":    LOGS_DIR / "app.log",
            "maxBytes":    15 * 1024 * 1024,   # 15 MB
            "backupCount": 10,
            "formatter":   "verbose",
        },
        "error_file": {
            "class":       "logging.handlers.RotatingFileHandler",
            "filename":    LOGS_DIR / "errors.log",
            "maxBytes":    10 * 1024 * 1024,
            "backupCount": 5,
            "level":       "ERROR",
            "formatter":   "verbose",
        },
        "sentry": {
            "level":   "ERROR",
            "class":   "sentry_sdk.integrations.logging.EventHandler",
            "filters": ["require_debug_false"],
        },
    },
    "root": {
        "handlers": ["console", "app_file", "error_file"],
        "level":    "INFO",
    },
    "loggers": {
        "django":            {"handlers": ["console", "app_file", "error_file"], "level": "INFO",    "propagate": False},
        "django.security":   {"handlers": ["error_file", "sentry"],              "level": "WARNING", "propagate": False},
        "django.request":    {"handlers": ["error_file", "sentry"],              "level": "ERROR",   "propagate": False},
    },
}

# Sentry (solo si DSN está definido)
_SENTRY_DSN = os.environ.get("SENTRY_DSN", "")
if _SENTRY_DSN:
    import sentry_sdk
    from sentry_sdk.integrations.django import DjangoIntegration
    from sentry_sdk.integrations.logging import LoggingIntegration

    sentry_sdk.init(
        dsn=_SENTRY_DSN,
        integrations=[
            DjangoIntegration(transaction_style="url"),
            LoggingIntegration(level=logging.INFO, event_level=logging.ERROR),
        ],
        traces_sample_rate=float(os.environ.get("SENTRY_TRACES_SAMPLE_RATE", "0.1")),
        send_default_pii=False,       # No enviar datos personales a Sentry
        environment="production",
        release=os.environ.get("APP_VERSION", "unknown"),
    )

# ─── Email en producción ──────────────────────────────────────
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

# ─── Performance ──────────────────────────────────────────────
# Conexiones persistentes a PostgreSQL
DATABASES["default"]["CONN_MAX_AGE"] = int(os.environ.get("DB_CONN_MAX_AGE", 60))

# Compresión de estáticos con WhiteNoise
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"
