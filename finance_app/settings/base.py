# finance_app/settings/base.py
"""
Configuración base compartida por todos los entornos.
No usar directamente — importar desde development.py o production.py.
"""
from pathlib import Path
import os
from decimal import getcontext
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")

# ─── Clave secreta ────────────────────────────────────────────
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")

# ─── Apps ─────────────────────────────────────────────────────
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Proyecto
    "core",
    "users",
    "income",
    "expenses",
    "investments",
    "goals",
    "dashboard",
    "ai_advisor",
    "budgets",
    "recurring",
]

# ─── Middleware ───────────────────────────────────────────────
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",          # Estáticos en producción
    "core.middleware.RequestIDMiddleware",                 # UUID por request
    "core.middleware.RequestTimingMiddleware",             # Medir latencia
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "core.middleware.PageViewMiddleware",               # Tracking de uso por vista
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF    = "finance_app.urls"
WSGI_APPLICATION = "finance_app.wsgi.application"

# ─── Templates ────────────────────────────────────────────────
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ─── Base de datos ────────────────────────────────────────────
DATABASES = {
    "default": {
        "ENGINE":   "django.db.backends.postgresql",
        "NAME":     os.environ.get("POSTGRES_DB",       "financeapp"),
        "USER":     os.environ.get("POSTGRES_USER",     "financeapp"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
        "HOST":     os.environ.get("POSTGRES_HOST",     "db"),
        "PORT":     os.environ.get("POSTGRES_PORT",     "5432"),
        "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", 60)),
        "OPTIONS": {
            "connect_timeout": 10,
        },
    }
}

# ─── Auth ─────────────────────────────────────────────────────
AUTH_USER_MODEL        = "users.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL             = "users:login"
LOGIN_REDIRECT_URL    = "dashboard:overview"
LOGOUT_REDIRECT_URL   = "users:login"

# ─── Internacionalización ─────────────────────────────────────
LANGUAGE_CODE      = "es-es"
TIME_ZONE          = os.environ.get("TIME_ZONE", "America/Mexico_City")
USE_I18N           = True
USE_L10N           = False


USE_TZ             = True
DATE_FORMAT        = "d/m/Y"
DATETIME_FORMAT    = "d/m/Y H:i"
DATE_INPUT_FORMATS = ["%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"]

# ─── Archivos estáticos ───────────────────────────────────────
STATIC_URL         = "/static/"
STATIC_ROOT        = BASE_DIR / "staticfiles"
STATICFILES_DIRS   = [BASE_DIR / "static"]
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

# ─── Archivos media ───────────────────────────────────────────
MEDIA_URL  = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ─── Decimal precision (BTC) ──────────────────────────────────
getcontext().prec = 28

# ─── Sesiones ─────────────────────────────────────────────────
SESSION_COOKIE_AGE     = 60 * 60 * 24 * 7   # 1 semana
SESSION_COOKIE_HTTPONLY = True
SESSION_SAVE_EVERY_REQUEST = False


# ─── Seguridad HTTP (base) ─────────────────────────────────
# Estos valores son seguros en todos los entornos.
# Producción puede sobrescribirlos con valores más estrictos.
X_FRAME_OPTIONS                  = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF      = True
SECURE_BROWSER_XSS_FILTER        = True
SECURE_REFERRER_POLICY           = "strict-origin-when-cross-origin"
SESSION_COOKIE_SAMESITE          = "Lax"
CSRF_COOKIE_SAMESITE             = "Lax"
CSRF_COOKIE_HTTPONLY             = True

# ─── Cache ────────────────────────────────────────────────────
_REDIS_URL = os.environ.get("CACHE_URL", "")
if _REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND":  "django.core.cache.backends.redis.RedisCache",
            "LOCATION": _REDIS_URL,
            "OPTIONS":  {"socket_connect_timeout": 5, "socket_timeout": 5},
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND":  "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "financeapp-cache",
        }
    }

# ─── Email ────────────────────────────────────────────────────
EMAIL_BACKEND       = os.environ.get("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL  = os.environ.get("DEFAULT_FROM_EMAIL", "Finance App <noreply@financeapp.local>")
EMAIL_HOST          = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT          = int(os.environ.get("EMAIL_PORT", 587))
EMAIL_USE_TLS       = os.environ.get("EMAIL_USE_TLS", "True") == "True"
EMAIL_HOST_USER     = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
SERVER_EMAIL        = DEFAULT_FROM_EMAIL

# ─── Proyecto ─────────────────────────────────────────────────
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
APP_BASE_URL      = os.environ.get("APP_BASE_URL", "http://localhost:8000")
