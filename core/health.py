# core/health.py
"""
Endpoint de health check para Docker HEALTHCHECK, balanceadores de carga y uptime monitors.

GET /health/          → Verificación rápida (solo responde 200)
GET /health/detailed/ → Verifica DB, cache y dependencias (uso interno / monitoreo)
"""
import time
import logging
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)


@never_cache
@require_GET
def health_simple(request):
    """
    Health check rápido — usado por Nginx y Docker.
    Retorna 200 si la app arrancó correctamente.
    No verifica dependencias externas para no agregar latencia.
    """
    return JsonResponse({"status": "ok"}, status=200)


@never_cache
@require_GET
def health_detailed(request):
    """
    Health check detallado — solo para staff/monitoreo interno.
    Verifica: DB, cache.
    """
    # Restringir a IPs internas o usuarios staff
    # Permite acceso local (Docker) o staff autenticado
    allowed_ip_prefixes = ("127.", "10.", "172.", "::1")
    remote_ip = request.META.get("REMOTE_ADDR", "")
    is_local = any(remote_ip.startswith(p) for p in allowed_ip_prefixes)
    is_staff  = request.user.is_authenticated and request.user.is_staff

    if not is_local and not is_staff:
        from django.http import HttpResponse
        return HttpResponse(status=404)  # No revelar que el endpoint existe
    checks = {}
    overall_ok = True
    start_total = time.monotonic()

    # ── Base de datos ──────────────────────────────────────
    t0 = time.monotonic()
    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        checks["database"] = {
            "status":     "ok",
            "latency_ms": round((time.monotonic() - t0) * 1000, 1),
        }
    except Exception as e:
        logger.error("Health check DB falló: %s", e)
        checks["database"] = {"status": "error", "detail": str(e)}
        overall_ok = False

    # ── Cache ──────────────────────────────────────────────
    t0 = time.monotonic()
    try:
        from django.core.cache import cache
        cache.set("_health_check", "ok", timeout=10)
        val = cache.get("_health_check")
        if val != "ok":
            raise ValueError("Cache read/write falló")
        checks["cache"] = {
            "status":     "ok",
            "latency_ms": round((time.monotonic() - t0) * 1000, 1),
        }
    except Exception as e:
        logger.warning("Health check Cache falló: %s", e)
        checks["cache"] = {"status": "degraded", "detail": str(e)}
        # Cache degradada no es error crítico

    status_code = 200 if overall_ok else 503
    return JsonResponse({
        "status":        "ok" if overall_ok else "error",
        "checks":        checks,
        "total_ms":      round((time.monotonic() - start_total) * 1000, 1),
    }, status=status_code)
