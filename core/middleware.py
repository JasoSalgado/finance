# core/middleware.py
"""
Middlewares personalizados:

1. RequestIDMiddleware:   Asigna un ID único a cada request. Aparece en logs
                          y en la cabecera X-Request-ID de la respuesta.
                          Facilita correlacionar logs con errores en Sentry.

2. RequestTimingMiddleware: Mide el tiempo de cada request y lo añade al log.

Uso (añadir a MIDDLEWARE en settings, DESPUÉS de SecurityMiddleware):
    "core.middleware.RequestIDMiddleware",
    "core.middleware.RequestTimingMiddleware",
"""
import time
import uuid
import logging
import threading

logger = logging.getLogger(__name__)

# Thread-local para que el request ID esté disponible en cualquier parte
_request_id_local = threading.local()


def get_current_request_id() -> str:
    """Retorna el request ID del hilo actual, o vacío si no hay."""
    return getattr(_request_id_local, "request_id", "")


class RequestIDMiddleware:
    """
    Asigna UUID único a cada request HTTP.
    - Lee X-Request-ID del cliente (útil para Nginx → Gunicorn)
    - O genera uno nuevo si no viene
    - Lo propaga en la respuesta como X-Request-ID
    - Lo adjunta al scope de Sentry si está instalado
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = (
            request.headers.get("X-Request-Id")
            or request.headers.get("X-Request-ID")
            or str(uuid.uuid4())
        )
        request.request_id = request_id
        _request_id_local.request_id = request_id

        # Adjuntar a Sentry para correlacionar errores
        try:
            import sentry_sdk
            sentry_sdk.set_tag("request_id", request_id)
        except ImportError:
            pass

        response = self.get_response(request)
        response["X-Request-ID"] = request_id
        _request_id_local.request_id = ""
        return response


class RequestTimingMiddleware:
    """
    Registra el tiempo de respuesta de cada request en el log.
    Marca con WARNING los que superen el umbral configurado.
    """
    SLOW_REQUEST_THRESHOLD_MS = 1000  # 1 segundo

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.monotonic()
        response = self.get_response(request)
        elapsed_ms = (time.monotonic() - start) * 1000

        # No loggear estáticos ni health check
        path = request.path
        if path.startswith(("/static/", "/media/", "/health")):
            return response

        log_fn = logger.warning if elapsed_ms > self.SLOW_REQUEST_THRESHOLD_MS else logger.debug
        log_fn(
            "request completed",
            extra={
                "method":     request.method,
                "path":       path,
                "status":     response.status_code,
                "elapsed_ms": round(elapsed_ms, 1),
                "request_id": get_current_request_id(),
            },
        )
        return response


class PageViewMiddleware:
    """
    Registra en BD cada request de usuarios autenticados (GET y POST).
    Excluye: /static/, /media/, /health/, /admin/, /favicon.ico

    Añadir en settings MIDDLEWARE después de AuthenticationMiddleware:
        "core.middleware.PageViewMiddleware",
    """
    EXCLUDE_PREFIXES = ("/static/", "/media/", "/health/", "/admin/", "/favicon")
    EXCLUDE_EXTENSIONS = (".css", ".js", ".png", ".jpg", ".ico", ".woff", ".woff2", ".map")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.monotonic()
        response = self.get_response(request)

        # Solo loggear usuarios autenticados y rutas relevantes
        path = request.path
        if not self._should_track(request, path):
            return response

        elapsed_ms = int((time.monotonic() - start) * 1000)

        try:
            from core.models import PageView
            # Resolve view name safely
            view_name = ""
            try:
                from django.urls import resolve
                match = resolve(path)
                ns    = match.namespace
                name  = match.url_name
                view_name = f"{ns}:{name}" if ns else (name or "")
            except Exception:
                pass

            # Client IP
            forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
            ip = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR", "")

            PageView.objects.create(
                user        = request.user if request.user.is_authenticated else None,
                path        = path[:500],
                view_name   = view_name[:200],
                method      = request.method,
                status_code = response.status_code,
                duration_ms = elapsed_ms,
                session_key = (request.session.session_key or "")[:40] if hasattr(request, "session") else "",
                ip_address  = ip[:45] if ip else None,
                user_agent  = request.META.get("HTTP_USER_AGENT", "")[:300],
            )
        except Exception as e:
            logger.debug("PageViewMiddleware error: %s", e)

        return response

    def _should_track(self, request, path):
        """Return True if the request should be recorded as a PageView.

            The operation is:
                1. Skip unauthenticated users.
                2. Skip paths matching EXCLUDE_PREFIXES (/static/, /admin/, etc.).
                3. Skip paths ending with static file extensions.
                4. Return True for everything else.
        """
        if not request.user.is_authenticated:
            return False
        if any(path.startswith(p) for p in self.EXCLUDE_PREFIXES):
            return False
        if any(path.endswith(ext) for ext in self.EXCLUDE_EXTENSIONS):
            return False
        return True
