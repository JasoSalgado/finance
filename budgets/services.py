# budgets/services.py
"""
Lógica de negocio de presupuestos.
Calcula el gasto real vs el presupuesto definido para cada categoría/mes.
"""
from decimal import Decimal
from django.db.models import Sum
from .models import Budget
from expenses.models import Expense


def get_budgets_with_spending(user, month: int, year: int) -> list:
    """
    Retorna una lista de dicts con el presupuesto y el gasto real para cada
    categoría del mes/año indicado.

    Cada dict contiene:
        - budget:       objeto Budget
        - spent:        Decimal — lo gastado en esa categoría ese mes
        - remaining:    Decimal — lo que queda (puede ser negativo si se pasó)
        - pct:          float   — porcentaje usado (0–100+)
        - status:       "ok" | "warning" | "danger"
    """
    budgets = Budget.objects.filter(user=user, month=month, year=year)
    result  = []

    for b in budgets:
        spent = (
            Expense.objects.filter(
                user=user,
                category=b.category,
                date__month=month,
                date__year=year,
            ).aggregate(t=Sum("amount"))["t"] or Decimal("0")
        )

        remaining = b.amount - spent
        pct       = float(spent / b.amount * 100) if b.amount > 0 else 0.0

        if pct >= 100:
            status = "danger"
        elif pct >= 80:
            status = "warning"
        else:
            status = "ok"

        result.append({
            "budget":    b,
            "spent":     spent,
            "remaining": remaining,
            "pct":       round(min(pct, 100), 1),   # cap en 100 para la barra
            "pct_real":  round(pct, 1),              # valor real (puede superar 100)
            "status":    status,
        })

    # Ordenar: primero los más críticos
    order = {"danger": 0, "warning": 1, "ok": 2}
    result.sort(key=lambda x: order[x["status"]])
    return result


def get_current_month_budgets(user) -> list:
    """Shortcut: presupuestos del mes actual."""
    from django.utils import timezone
    now = timezone.now()
    return get_budgets_with_spending(user, now.month, now.year)
