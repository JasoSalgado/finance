# recurring/services.py
"""
Lógica para procesar transacciones recurrentes.

process_recurring_for_user(user, target_date):
    Evalúa cada RecurringTransaction activa del usuario y crea
    el Income/Expense correspondiente si corresponde a target_date.

process_all_recurring(target_date):
    Itera todos los usuarios y llama a process_recurring_for_user.
    Usado desde el management command `process_recurring`.
"""

import logging
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model

from .models import RecurringTransaction

logger = logging.getLogger(__name__)

User = get_user_model()


def _should_run(rt: RecurringTransaction, target: date) -> bool:
    """Determina si una RecurringTransaction debe ejecutarse en target."""
    if not rt.is_active:
        return False
    if target < rt.start_date:
        return False
    if rt.end_date and target > rt.end_date:
        return False

    if rt.frequency == "monthly":
        # Corre si el día del mes coincide y no se ha corrido este mes
        if target.day != rt.day_of_month:
            return False
        if rt.last_run and rt.last_run.year == target.year and rt.last_run.month == target.month:
            return False

    elif rt.frequency == "biweekly":
        # Corre el día_of_month y 15 días después
        due_days = {rt.day_of_month, rt.day_of_month + 15}
        if target.day not in due_days:
            return False
        if rt.last_run and (target - rt.last_run).days < 14:
            return False

    elif rt.frequency == "weekly":
        # Corre cada 7 días desde start_date
        delta = (target - rt.start_date).days
        if delta % 7 != 0:
            return False
        if rt.last_run and (target - rt.last_run).days < 7:
            return False

    return True


def process_recurring_for_user(user, target_date: date = None) -> int:
    """
    Procesa las transacciones recurrentes del usuario para target_date.
    Retorna el número de transacciones generadas.
    """
    if target_date is None:
        target_date = date.today()

    from income.models import Income
    from expenses.models import Expense
    from core.utils import invalidate_dashboard_cache

    generated = 0
    rts = RecurringTransaction.objects.filter(user=user, is_active=True)

    for rt in rts:
        if not _should_run(rt, target_date):
            continue

        try:
            if rt.type == "income":
                Income.objects.create(
                    user=user,
                    amount=rt.amount,
                    category=rt.category,
                    description=f"{rt.name} (recurrente)",
                    date=target_date,
                )
            else:
                Expense.objects.create(
                    user=user,
                    amount=rt.amount,
                    category=rt.category,
                    description=f"{rt.name} (recurrente)",
                    date=target_date,
                )

            rt.last_run = target_date
            rt.save(update_fields=["last_run"])
            generated += 1
            logger.info("Transacción recurrente '%s' generada para usuario %s", rt.name, user.id)

        except Exception as e:
            logger.error("Error generando recurrente '%s' para usuario %s: %s", rt.name, user.id, e, exc_info=True)

    if generated:
        invalidate_dashboard_cache(user)

    return generated


def process_all_recurring(target_date: date = None) -> dict:
    """Procesa recurrentes para todos los usuarios. Retorna resumen."""
    if target_date is None:
        target_date = date.today()

    total_users = 0
    total_generated = 0

    for user in User.objects.filter(is_active=True):
        count = process_recurring_for_user(user, target_date)
        if count:
            total_users += 1
            total_generated += count

    logger.info("Recurrentes procesadas: %d transacciones para %d usuarios", total_generated, total_users)
    return {"users": total_users, "generated": total_generated}
