# apps/dashboard/services.py
"""
Servicios del Dashboard

Este módulo centraliza TODA la lógica necesaria para construir el contexto del
Dashboard, incluyendo:

- Totales de ingresos y gastos
- Balance general
- Métricas de portafolio BTC
- Metas con progreso
- Datos agregados por mes (para gráficos futuros)
- Datos agregados por categoría
- Manejo defensivo de errores
- Documentación clara y mantenible

El objetivo es que la vista `overview()` solo llame a `get_dashboard_context()`
y reciba un diccionario completo, seguro y consistente.
"""

from decimal import Decimal
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from income.models import Income
from expenses.models import Expense
from investments.services import (
    get_portfolio_metrics,
    get_user_btc_totals,
    get_total_usd_invested,
)
from goals.models import Goal


# ============================================================
# 1. Totales simples
# ============================================================

def get_total_income(user):
    """
    Retorna el total de ingresos del usuario como Decimal.
    Siempre retorna un valor válido (0.00 si no hay ingresos).
    """
    total = (
        Income.objects.filter(user=user)
        .aggregate(total=Sum("amount"))["total"]
        or Decimal("0.00")
    )
    return total


def get_total_expenses(user):
    """
    Retorna el total de gastos del usuario como Decimal.
    Siempre retorna un valor válido (0.00 si no hay gastos).
    """
    total = (
        Expense.objects.filter(user=user)
        .aggregate(total=Sum("amount"))["total"]
        or Decimal("0.00")
    )
    return total


# ============================================================
# 2. Metas con progreso
# ============================================================

def get_goals_with_progress(user):
    """
    Retorna todas las metas del usuario con un atributo adicional:
    goal.progress = porcentaje (0–100)

    Maneja errores defensivamente y garantiza que progress siempre exista.
    """
    goals = Goal.objects.filter(user=user)

    for g in goals:
        try:
            if g.target_amount > 0:
                g.progress = float((g.current_amount / g.target_amount) * 100)
            else:
                g.progress = 0.0

            # Asegurar rango válido
            if g.progress < 0:
                g.progress = 0.0
            if g.progress > 100:
                g.progress = 100.0

        except Exception:
            g.progress = 0.0

    return goals


# ============================================================
# 3. Datos agregados por mes (para gráficos futuros)
# ============================================================

def get_monthly_income_expense(user):
    """
    Retorna dos listas de diccionarios:
    - income_monthly: [{month: date, total: Decimal}, ...]
    - expense_monthly: [{month: date, total: Decimal}, ...]

    Estos datos permiten construir gráficos sin recalcular nada.
    """
    income_monthly = (
        Income.objects.filter(user=user)
        .annotate(month=TruncMonth("date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )

    expense_monthly = (
        Expense.objects.filter(user=user)
        .annotate(month=TruncMonth("date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )

    return list(income_monthly), list(expense_monthly)


# ============================================================
# 4. Datos agregados por categoría
# ============================================================

def get_expenses_by_category(user):
    """
    Retorna una lista de diccionarios:
    [{category: str, total: Decimal}, ...]

    Útil para gráficos de pastel o análisis de gastos.
    """
    qs = (
        Expense.objects.filter(user=user)
        .values("category")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    return list(qs)


# ============================================================
# 5. Contexto completo del Dashboard
# ============================================================

def get_dashboard_context(user):
    """
    Construye y retorna TODO el contexto necesario para el Dashboard.

    Este es el único punto que la vista overview() debe llamar.
    """

    # Totales simples
    total_income = get_total_income(user)
    total_expenses = get_total_expenses(user)
    balance = (total_income - total_expenses).quantize(Decimal("0.01"))

    # Metas
    goals = get_goals_with_progress(user)

    # BTC (defensivo)
    try:
        btc_metrics = get_portfolio_metrics(user)
    except Exception:
        btc_metrics = {
            "btc_total": Decimal("0"),
            "total_usd_invertido": Decimal("0"),
            "precio_promedio": None,
            "valor_actual": None,
            "roi": None,
            "precio_actual": None,
        }

    # Datos agregados
    income_monthly, expense_monthly = get_monthly_income_expense(user)
    expenses_by_category = get_expenses_by_category(user)

    # Datos para gráficas (últimos 6 meses, formato JSON-safe)
    chart_data = _build_chart_data(income_monthly, expense_monthly, expenses_by_category)

    # Presupuestos del mes actual
    try:
        from budgets.services import get_current_month_budgets
        budgets_data = get_current_month_budgets(user)
    except Exception:
        budgets_data = []

    # Últimas transacciones (5 ingresos + 5 gastos, mezclados y ordenados por fecha)
    recent_transactions = _get_recent_transactions(user, limit=10)

    return {
        "total_income":          total_income,
        "total_expenses":        total_expenses,
        "balance":               balance,
        "btc_metrics":           btc_metrics,
        "goals":                 goals,
        "income_monthly":        income_monthly,
        "expense_monthly":       expense_monthly,
        "expenses_by_category":  expenses_by_category,
        "chart_data":            chart_data,
        "budgets_data":          budgets_data,
        "recent_transactions":   recent_transactions,
    }


def _get_recent_transactions(user, limit=10) -> list:
    """
    Retorna las últimas `limit` transacciones (ingresos + gastos) mezcladas y ordenadas por fecha desc.
    Cada item tiene: date, type ('income'/'expense'), category, description, amount.
    """
    from itertools import chain

    incomes = Income.objects.filter(user=user).order_by("-date", "-created_at")[:limit]
    expenses = Expense.objects.filter(user=user).order_by("-date", "-created_at")[:limit]

    combined = []
    for obj in incomes:
        combined.append({
            "date":        obj.date,
            "type":        "income",
            "category":    obj.category or "Sin categoría",
            "description": obj.description or "—",
            "amount":      obj.amount,
        })
    for obj in expenses:
        combined.append({
            "date":        obj.date,
            "type":        "expense",
            "category":    obj.category or "Sin categoría",
            "description": obj.description or "—",
            "amount":      obj.amount,
        })

    combined.sort(key=lambda x: x["date"], reverse=True)
    return combined[:limit]


def _build_chart_data(income_monthly, expense_monthly, expenses_by_category) -> dict:
    """
    Prepara los datos de gráficas en formato JSON-safe para Chart.js.
    Últimos 6 meses para barras; todas las categorías para la dona.
    """
    import json
    from datetime import date

    MONTH_NAMES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun",
                   "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]

    # Construir mapa mes→total
    income_map  = {(r["month"].year, r["month"].month): float(r["total"]) for r in income_monthly}
    expense_map = {(r["month"].year, r["month"].month): float(r["total"]) for r in expense_monthly}

    # Últimos 6 meses
    now    = timezone.now()
    labels, inc_vals, exp_vals = [], [], []
    for i in range(5, -1, -1):
        m = now.month - i
        y = now.year
        while m <= 0:
            m += 12
            y -= 1
        labels.append(f"{MONTH_NAMES[m-1]} {str(y)[-2:]}")
        inc_vals.append(income_map.get((y, m), 0))
        exp_vals.append(expense_map.get((y, m), 0))

    # Dona de categorías
    cat_labels = [r["category"] or "Sin categoría" for r in expenses_by_category[:8]]
    cat_values = [float(r["total"]) for r in expenses_by_category[:8]]

    return {
        "bar_labels":    json.dumps(labels),
        "bar_income":    json.dumps(inc_vals),
        "bar_expenses":  json.dumps(exp_vals),
        "donut_labels":  json.dumps(cat_labels),
        "donut_values":  json.dumps(cat_values),
    }
