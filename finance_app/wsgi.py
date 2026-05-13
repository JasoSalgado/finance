"""WSGI config for finance_app project."""
import os
from django.core.wsgi import get_wsgi_application

env = os.environ.get("DJANGO_ENV", "production")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", f"finance_app.settings.{env}")

application = get_wsgi_application()
