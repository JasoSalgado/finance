# ai_advisor/services.py
"""
Servicios del Asesor Financiero con IA.

Responsabilidades:
- Construir el contexto financiero del usuario para enviarlo a Claude
- Llamar a la API de Anthropic
- Parsear alertas desde la respuesta
- Manejar errores de red/API de forma segura
"""

import json
import logging
import os
from decimal import Decimal

import requests
from django.core.cache import cache

logger = logging.getLogger(__name__)

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_MODEL   = "claude-sonnet-4-5"
ALERTS_CACHE_TTL  = 1800   # 30 minutos
MAX_CHAT_HISTORY  = 10     # pares de mensajes a conservar en sesión


# ─────────────────────────────────────────────
# 1. Construcción del contexto financiero
# ─────────────────────────────────────────────

def build_financial_context(user) -> dict:
    """
    Recopila todos los datos financieros del usuario y los devuelve
    como diccionario serializable.
    """
    from income.models import Income
    from expenses.models import Expense
    from investments.services import get_portfolio_metrics
    from goals.models import Goal
    from django.db.models import Sum

    total_income = (
        Income.objects.filter(user=user)
        .aggregate(t=Sum("amount"))["t"] or Decimal("0")
    )
    income_by_category = list(
        Income.objects.filter(user=user)
        .values("category")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )

    total_expenses = (
        Expense.objects.filter(user=user)
        .aggregate(t=Sum("amount"))["t"] or Decimal("0")
    )
    expenses_by_category = list(
        Expense.objects.filter(user=user)
        .values("category")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )

    balance = total_income - total_expenses

    goals_data = []
    for g in Goal.objects.filter(user=user):
        pct = float(g.current_amount / g.target_amount * 100) if g.target_amount > 0 else 0
        goals_data.append({
            "title": g.title,
            "target": float(g.target_amount),
            "current": float(g.current_amount),
            "progress_pct": round(pct, 1),
            "is_completed": g.is_completed,
        })

    btc_metrics = {}
    try:
        m = get_portfolio_metrics(user)
        btc_metrics = {
            "btc_held":          float(m["btc_total"]),
            "usd_invested":      float(m["total_usd_invertido"]),
            "current_value_usd": float(m["valor_actual"])   if m["valor_actual"]   else None,
            "roi_pct":           float(m["roi"])             if m["roi"]             else None,
            "avg_buy_price":     float(m["precio_promedio"]) if m["precio_promedio"] else None,
            "current_price":     float(m["precio_actual"])   if m["precio_actual"]   else None,
        }
    except Exception as e:
        logger.warning("Error obteniendo métricas BTC para contexto IA: %s", e)

    # Presupuestos del mes actual
    budgets_data = []
    try:
        from budgets.services import get_current_month_budgets
        for item in get_current_month_budgets(user):
            budgets_data.append({
                "category":  item["budget"].category,
                "limit":     float(item["budget"].amount),
                "spent":     float(item["spent"]),
                "pct":       item["pct_real"],
                "status":    item["status"],
            })
    except Exception as e:
        logger.warning("Error obteniendo presupuestos para contexto IA: %s", e)

    return {
        "username":             user.username,
        "balance_usd":          float(balance),
        "total_income_usd":     float(total_income),
        "total_expenses_usd":   float(total_expenses),
        "income_by_category":   [
            {"category": i["category"] or "Sin categoría", "total": float(i["total"])}
            for i in income_by_category
        ],
        "expenses_by_category": [
            {"category": e["category"] or "Sin categoría", "total": float(e["total"])}
            for e in expenses_by_category
        ],
        "goals":   goals_data,
        "bitcoin": btc_metrics,
        "budgets": budgets_data,
    }


def _context_to_text(ctx: dict) -> str:
    """Convierte el contexto financiero a texto legible para el prompt."""
    lines = [
        f"Usuario: {ctx['username']}",
        f"Balance total: ${ctx['balance_usd']:,.2f} USD",
        f"Ingresos totales: ${ctx['total_income_usd']:,.2f} USD",
        f"Gastos totales: ${ctx['total_expenses_usd']:,.2f} USD",
    ]

    if ctx["income_by_category"]:
        lines.append("\nIngresos por categoría:")
        for i in ctx["income_by_category"]:
            lines.append(f"  - {i['category']}: ${i['total']:,.2f}")

    if ctx["expenses_by_category"]:
        lines.append("\nGastos por categoría:")
        for e in ctx["expenses_by_category"]:
            lines.append(f"  - {e['category']}: ${e['total']:,.2f}")

    if ctx["goals"]:
        lines.append("\nMetas financieras:")
        for g in ctx["goals"]:
            status = "✓ Completada" if g["is_completed"] else f"{g['progress_pct']}% completada"
            lines.append(f"  - {g['title']}: ${g['current']:,.2f} / ${g['target']:,.2f} ({status})")

    if ctx["bitcoin"]:
        b = ctx["bitcoin"]
        lines.append("\nPortafolio Bitcoin:")
        lines.append(f"  - BTC en posesión: {b['btc_held']:.8f} BTC")
        if b.get("usd_invested"):
            lines.append(f"  - USD invertido: ${b['usd_invested']:,.2f}")
        if b.get("current_value_usd"):
            lines.append(f"  - Valor actual: ${b['current_value_usd']:,.2f}")
        if b.get("roi_pct") is not None:
            lines.append(f"  - ROI: {b['roi_pct']:+.2f}%")
        if b.get("current_price"):
            lines.append(f"  - Precio BTC actual: ${b['current_price']:,.2f}")

    if ctx.get("budgets"):
        lines.append("\nPresupuestos del mes:")
        for b in ctx["budgets"]:
            status_label = {"ok": "✓", "warning": "⚠", "danger": "✗"}.get(b["status"], "")
            lines.append(f"  {status_label} {b['category']}: ${b['spent']:,.2f} / ${b['limit']:,.2f} ({b['pct']}%)")

    return "\n".join(lines)


# ─────────────────────────────────────────────
# 2. Llamada base a la API de Anthropic
# ─────────────────────────────────────────────

def _call_anthropic(system_prompt: str, messages: list, max_tokens: int = 1024) -> str:
    """Llama a la API de Anthropic y devuelve el texto de la respuesta."""
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY no está configurada en las variables de entorno.")

    headers = {
        "x-api-key":            api_key,
        "anthropic-version":    "2023-06-01",
        "content-type":         "application/json",
    }
    payload = {
        "model":      ANTHROPIC_MODEL,
        "max_tokens": max_tokens,
        "system":     system_prompt,
        "messages":   messages,
    }

    resp = requests.post(ANTHROPIC_API_URL, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()["content"][0]["text"]


# ─────────────────────────────────────────────
# 3. Alertas inteligentes
# ─────────────────────────────────────────────

ALERTS_SYSTEM_PROMPT = """Eres un asesor financiero personal experto y empático.
Recibirás el resumen financiero de un usuario y debes generar alertas útiles y accionables.

Responde ÚNICAMENTE con un objeto JSON con esta estructura exacta (sin texto extra, sin markdown):
{
  "alerts": [
    {
      "level": "danger|warning|info|success",
      "icon": "emoji apropiado",
      "title": "título corto (máx 8 palabras)",
      "message": "mensaje explicativo y accionable (máx 30 palabras)"
    }
  ]
}

Reglas:
- Genera entre 2 y 4 alertas, priorizando las más importantes
- "danger"  → situación crítica (balance negativo, meta imposible)
- "warning" → situación a mejorar (gasto excesivo, meta en riesgo)
- "info"    → observación neutral útil
- "success" → logro positivo (meta completada, ROI positivo)
- Sé específico con los números reales del usuario
- Responde en español
- No hagas recomendaciones de inversión específicas en activos concretos"""


def get_ai_alerts(user) -> list:
    """
    Genera alertas inteligentes para el usuario.
    Cachea 30 min. Siempre retorna lista (vacía si hay error).
    """
    cache_key = f"ai_alerts_{user.id}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        ctx  = build_financial_context(user)
        text = _context_to_text(ctx)

        raw = _call_anthropic(
            ALERTS_SYSTEM_PROMPT,
            [{"role": "user", "content": f"Estos son mis datos financieros:\n\n{text}"}],
            max_tokens=600,
        )

        # Limpiar posibles markdown fences
        raw = raw.strip()
        for fence in ("```json", "```"):
            raw = raw.removeprefix(fence).removesuffix("```").strip()

        data   = json.loads(raw)
        alerts = [
            a for a in data.get("alerts", [])
            if all(k in a for k in ("level", "icon", "title", "message"))
        ]

        cache.set(cache_key, alerts, ALERTS_CACHE_TTL)
        logger.info("Alertas IA generadas para usuario %s: %d", user.id, len(alerts))
        return alerts

    except Exception as e:
        logger.error("Error generando alertas IA para usuario %s: %s", user.id, e, exc_info=True)
        return []


def invalidate_ai_alerts_cache(user):
    """Invalida el cache de alertas cuando cambian los datos del usuario."""
    cache.delete(f"ai_alerts_{user.id}")


# ─────────────────────────────────────────────
# 4. Chat financiero
# ─────────────────────────────────────────────

CHAT_SYSTEM_PROMPT = """Eres un asesor financiero personal inteligente, empático y directo.
Tienes acceso al resumen financiero actualizado del usuario que se incluye al inicio de cada conversación.

Normas:
- Responde siempre en español
- Sé conciso pero completo (máx 150 palabras por respuesta)
- Usa los datos reales del usuario para personalizar cada respuesta
- Si el usuario pregunta algo fuera del ámbito financiero, redirige amablemente
- No inventes datos que no estén en el contexto
- Puedes usar emojis con moderación para hacer la respuesta más legible
- No des recomendaciones de inversión específicas en activos concretos"""


def get_chat_response(user, user_message: str, history: list) -> str:
    """
    Genera una respuesta del chat financiero.

    Args:
        user:         usuario Django
        user_message: mensaje actual del usuario
        history:      lista [{"role": "user"|"assistant", "content": "..."}]

    Returns:
        Texto de respuesta del asistente
    """
    try:
        ctx    = build_financial_context(user)
        system = (
            CHAT_SYSTEM_PROMPT
            + f"\n\n--- DATOS FINANCIEROS ACTUALES DEL USUARIO ---\n{_context_to_text(ctx)}\n---"
        )

        # Limitar historial para no exceder tokens
        recent = history[-(MAX_CHAT_HISTORY * 2):]
        messages = recent + [{"role": "user", "content": user_message}]

        return _call_anthropic(system, messages, max_tokens=400).strip()

    except ValueError as e:
        logger.error("Config error en chat IA: %s", e)
        return "⚙️ El asesor IA no está configurado. Agrega ANTHROPIC_API_KEY en el archivo .env."

    except requests.exceptions.Timeout:
        logger.warning("Timeout en chat IA para usuario %s", user.id)
        return "⏱️ La respuesta tardó demasiado. Por favor intenta de nuevo."

    except requests.exceptions.RequestException as e:
        logger.error("Error de red en chat IA: %s", e)
        return "🌐 No se pudo conectar con el servicio de IA. Verifica tu conexión."

    except Exception as e:
        logger.error("Error en chat IA para usuario %s: %s", user.id, e, exc_info=True)
        return "❌ Ocurrió un error inesperado. Por favor intenta de nuevo."
