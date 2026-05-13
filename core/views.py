import logging
from datetime import date, datetime, timedelta
from functools import wraps
from io import BytesIO

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Count, Sum, Max
from django.db.models.functions import TruncDate, TruncHour
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required

from core.models import PageView
from core.ratelimit import is_rate_limited
from .exporters import export_to_xlsx
from .importers import import_transactions_from_csv, import_btc_from_csv

logger = logging.getLogger(__name__)


@login_required
def home(request):
	"""Redirige al dashboard principal para usuarios autenticados.

	Mantener una vista delgada: la lógica debe residir en `dashboard.services`.
	"""
	return redirect("dashboard:overview")


def handler403(request, exception=None):
	logger.warning("403 - acceso denegado para path: %s", getattr(request, "path", ""))
	return render(request, "core/403.html", status=403)


def handler404(request, exception=None):
	logger.warning("404 - recurso no encontrado para path: %s", getattr(request, "path", ""))
	return render(request, "core/404.html", status=404)


def handler500(request):
	logger.error("500 - error interno del servidor")
	return render(request, "core/500.html", status=500)

@login_required
def import_csv(request):
    """Vista para importar transacciones desde un archivo CSV."""

    if is_rate_limited(request, key="user", rate="20/h", group="import_csv"):
        messages.error(request, "Has excedido el limite de importaciones. Espera un momento.")
        return render(request, 'core/import_csv.html', {'result': None, 'active_tab': 'income'})

    result     = None
    active_tab = 'income'

    if request.method == 'POST':
        import_type = request.POST.get('import_type', 'income')
        active_tab  = 'btc' if import_type == 'btc' else 'income'

        csv_file = request.FILES.get('csv_file')
        if not csv_file:
            messages.error(request, 'Selecciona un archivo CSV.')
        elif not csv_file.name.lower().endswith('.csv'):
            messages.error(request, 'El archivo debe tener extension .csv')
        elif csv_file.size > 5 * 1024 * 1024:
            messages.error(request, 'El archivo es demasiado grande (max 5 MB).')
        elif csv_file.size == 0:
            messages.error(request, 'El archivo está vacío.')
        else:
            # Validar que el contenido sea texto plano (no un ejecutable disfrazado)
            header_bytes = csv_file.read(512)
            csv_file.seek(0)
            try:
                header_bytes.decode('utf-8-sig')
            except UnicodeDecodeError:
                try:
                    header_bytes.decode('latin-1')
                except Exception:
                    messages.error(request, 'El archivo no parece ser un CSV válido.')
                    csv_file = None  # skip processing below
            # Reject binary signatures (executables, Office files, zip, pdf)
            if csv_file is not None:
                binary_signatures = [b'\x00', b'PK\x03', b'%PDF', b'\xff\xfe', b'MZ']
                if any(header_bytes.startswith(sig) for sig in binary_signatures):
                    messages.error(request, 'El archivo contiene contenido binario no permitido.')
                    csv_file = None
            if import_type == 'btc':
                result = import_btc_from_csv(csv_file, request.user)
                result['_had_btc'] = result.get('created', 0) > 0
            else:
                result = import_transactions_from_csv(csv_file, request.user)

            created = result["created"]
            errors  = result["errors"]

            if created > 0:
                label = "transacciones BTC" if import_type == 'btc' else "transacciones"
                messages.success(request, f"{created} {label} importadas correctamente.")
                if result.get("_had_btc"):
                    return redirect("investments:list")

            if errors:
                messages.warning(request, f"{len(errors)} fila(s) con errores.")

    return render(request, 'core/import_csv.html', {
        'result':     result,
        'active_tab': active_tab,
    })

@login_required
def export_xlsx(request):
    """Exporta todas las finanzas del usuario a un archivo Excel."""

    try:
        from dashboard.services import get_dashboard_context
        context = get_dashboard_context(request.user)
        buf     = export_to_xlsx(request.user, context)
        filename = f"finanzas_{date.today().strftime('%Y%m%d')}.xlsx"
        response = HttpResponse(
            buf.read(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response
    except Exception as e:
        logger.error("Error exportando XLSX para usuario %s: %s", request.user.id, e, exc_info=True)
        messages.error(request, "Error al generar el archivo Excel. Intenta de nuevo.")
        return redirect("dashboard:overview")


# ============================================================
# ADMIN ANALYTICS — estadísticas de uso por usuario/vista
# ============================================================


def staff_required(view_func):
    """Decorador: solo staff/admin puede acceder."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
                    return redirect_to_login(request.get_full_path())
        if not request.user.is_staff:
                    raise PermissionDenied
        return view_func(request, *args, **kwargs)
    return wrapper


@staff_required
def admin_analytics(request):
    """
    Dashboard de analíticas para administradores.
    Muestra tiempo por vista, usuarios activos, heatmap de actividad.
    """
    return render(request, "core/admin_analytics.html", {})


@staff_required
def analytics_api(request):
    """
    API JSON que devuelve datos de analíticas.
    Parámetros GET:
      - range: 7d | 30d | 90d  (default: 30d)
      - user_id: filtrar por usuario específico
    """

    User = get_user_model()

    # ── Rango de fechas ───────────────────────────────────────
    range_param = request.GET.get("range", "30d")
    days = {"7d": 7, "30d": 30, "90d": 90}.get(range_param, 30)
    since = datetime.now() - timedelta(days=days)

    qs = PageView.objects.filter(created_at__gte=since)

    user_id = request.GET.get("user_id")
    if user_id:
        qs = qs.filter(user_id=user_id)

    # ── Usuarios activos ──────────────────────────────────────
    active_users = list(
        qs.filter(user__isnull=False)
        .values("user__id", "user__username")
        .annotate(
            visits=Count("id"),
            avg_ms=Avg("duration_ms"),
            total_ms=Sum("duration_ms"),
            last_seen=Max("created_at"),
        )
        .order_by("-visits")[:50]
    )
    for u in active_users:
        u["avg_ms"]   = round(u["avg_ms"] or 0)
        u["total_min"] = round((u["total_ms"] or 0) / 60000, 1)
        u["last_seen"] = u["last_seen"].strftime("%Y-%m-%d %H:%M") if u["last_seen"] else ""

    # ── Vistas más populares ──────────────────────────────────
    top_views = list(
        qs.exclude(view_name="")
        .values("view_name")
        .annotate(
            visits=Count("id"),
            avg_ms=Avg("duration_ms"),
            unique_users=Count("user", distinct=True),
        )
        .order_by("-visits")[:20]
    )
    for v in top_views:
        v["avg_ms"] = round(v["avg_ms"] or 0)

    # ── Actividad diaria (hits por día) ───────────────────────
    daily = list(
        qs.annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(visits=Count("id"), unique_users=Count("user", distinct=True))
        .order_by("day")
    )
    for d in daily:
        d["day"] = d["day"].strftime("%Y-%m-%d")

    # ── Heatmap hora × día-semana ─────────────────────────────
    hourly = list(
        qs.annotate(hour=TruncHour("created_at"))
        .values("hour")
        .annotate(visits=Count("id"))
        .order_by("hour")
    )
    heatmap = {}
    for h in hourly:
        dt = h["hour"]
        key = f"{dt.weekday()}_{dt.hour}"
        heatmap[key] = heatmap.get(key, 0) + h["visits"]

    # ── KPIs globales ─────────────────────────────────────────
    total_visits    = qs.count()
    unique_users_n  = qs.values("user").distinct().count()
    avg_response    = round(qs.aggregate(a=Avg("duration_ms"))["a"] or 0)
    slow_requests   = qs.filter(duration_ms__gt=1000).count()

    # ── Lista de usuarios para el filtro ─────────────────────
    all_users = list(
        User.objects.filter(is_active=True)
        .values("id", "username")
        .order_by("username")
    )

    # Tiempo por vista por usuario (desglose para admin panel)
    qs_all = PageView.objects.filter(created_at__gte=since)
    user_view_rows = list(
        qs_all.filter(user__isnull=False)
        .exclude(view_name="")
        .values("user__id", "user__username", "view_name")
        .annotate(
            total_ms=Sum("duration_ms"),
            visits=Count("id"),
        )
        .order_by("user__username", "-total_ms")
    )
    user_time_map = {}
    for row in user_view_rows:
        uid = row["user__id"]
        if uid not in user_time_map:
            user_time_map[uid] = {
                "user_id":  uid,
                "username": row["user__username"],
                "views": [],
                "total_min": 0,
            }
        total_min = round((row["total_ms"] or 0) / 60000, 2)
        user_time_map[uid]["views"].append({
            "view_name": row["view_name"],
            "total_min": total_min,
            "visits":    row["visits"],
        })
        user_time_map[uid]["total_min"] = round(
            user_time_map[uid]["total_min"] + total_min, 2
        )
    user_time_breakdown = sorted(
        user_time_map.values(), key=lambda x: x["total_min"], reverse=True
    )

    return JsonResponse({
        "kpis": {
            "total_visits":    total_visits,
            "unique_users":    unique_users_n,
            "avg_response_ms": avg_response,
            "slow_requests":   slow_requests,
            "days":            days,
        },
        "active_users":        active_users,
        "top_views":           top_views,
        "daily":               daily,
        "heatmap":             heatmap,
        "all_users":           all_users,
        "user_time_breakdown": user_time_breakdown,
    })
