# core/ratelimit.py
"""
Rate limiting sin dependencias externas.
Usa el cache de Django (funciona con locmem, Redis, Memcache).

Uso con decorador:
    @ratelimit(key="ip", rate="5/m", block=True)
    def login_view(request): ...

Uso manual:
    if is_rate_limited(request, key="ip", rate="5/m", group="login"):
        return HttpResponse("Too Many Requests", status=429)
"""
import hashlib
import logging
import time
from functools import wraps

from django.core.cache import cache
from django.http import HttpResponse

logger = logging.getLogger(__name__)


def _parse_rate(rate: str) -> tuple[int, int]:
    """'5/m' → (5, 60)   '10/h' → (10, 3600)   '100/d' → (100, 86400)"""
    count, period = rate.split("/")
    periods = {"s": 1, "m": 60, "h": 3600, "d": 86400}
    return int(count), periods[period.strip()]


def _get_client_ip(request) -> str:
    """Return the real client IP address from the request.

        The operation is:
            1. Check HTTP_X_FORWARDED_FOR (set by Nginx/proxies).
            2. If present, return the first IP in the list.
            3. Otherwise, fall back to REMOTE_ADDR.
    """
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def _cache_key(group: str, key_value: str) -> str:
    """Build a deterministic cache key for a rate-limit group and client identifier.

        The operation is:
            1. Concatenate 'rl:group:key_value'.
            2. MD5-hash the string to keep keys short and safe.
            3. Prepend 'rl_' for namespace clarity.
    """
    raw = f"rl:{group}:{key_value}"
    return "rl_" + hashlib.md5(raw.encode()).hexdigest()


def is_rate_limited(request, *, key: str = "ip", rate: str = "5/m", group: str = "default") -> bool:
    """
    Retorna True si el cliente excedió el límite.
    key: "ip" | "user" | cualquier string fijo
    """
    max_requests, window = _parse_rate(rate)

    if key == "ip":
        key_value = _get_client_ip(request)
    elif key == "user":
        key_value = str(request.user.pk) if request.user.is_authenticated else _get_client_ip(request)
    else:
        key_value = key

    cache_key = _cache_key(group, key_value)
    now       = int(time.time())
    window_start = now - window

    # Recuperar historial de timestamps
    history = cache.get(cache_key, [])
    # Filtrar solo los que están dentro de la ventana actual
    history = [t for t in history if t > window_start]

    if len(history) >= max_requests:
        logger.warning(
            "Rate limit alcanzado: group=%s key=%s requests=%d/%d window=%ds",
            group, key_value, len(history), max_requests, window,
        )
        return True

    # Registrar este request
    history.append(now)
    cache.set(cache_key, history, timeout=window + 10)
    return False


def ratelimit(key: str = "ip", rate: str = "5/m", block: bool = True, group: str = None):
    """
    Decorador de rate limiting para vistas Django.

    @ratelimit(key="ip", rate="5/m", block=True)
    def mi_vista(request): ...

    Si block=True y se supera el límite, retorna 429.
    Si block=False, setea request.limited = True y deja pasar.
    """
    def decorator(view_func):
        """Inner decorator returned by the ratelimit factory. Wraps the view function."""
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            """Wrapper that checks the rate limit on every call to the view."""
            _group = group or view_func.__name__
            limited = is_rate_limited(request, key=key, rate=rate, group=_group)
            request.limited = limited

            if limited and block:
                return HttpResponse(
                    "<h1>429 — Demasiadas solicitudes</h1>"
                    "<p>Has excedido el límite de intentos. Espera un momento e inténtalo de nuevo.</p>",
                    status=429,
                    content_type="text/html",
                )
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
