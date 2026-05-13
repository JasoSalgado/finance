# core/notifications.py
"""
Servicio de notificaciones por email.

send_weekly_summary(user):   Envía el resumen semanal a un usuario.
send_all_weekly_summaries(): Envía a todos los usuarios activos con email.
"""

import logging
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.db.models import Sum

logger = logging.getLogger(__name__)


def _get_week_data(user):
    """Recopila los datos de la semana actual para el resumen."""
    from income.models import Income
    from expenses.models import Expense
    from goals.models import Goal
    from dashboard.services import get_total_income, get_total_expenses

    today      = date.today()
    week_start = today - timedelta(days=today.weekday())   # Lunes
    week_end   = week_start + timedelta(days=6)            # Domingo

    week_income = (
        Income.objects.filter(user=user, date__gte=week_start, date__lte=today)
        .aggregate(t=Sum("amount"))["t"] or Decimal("0")
    )
    week_expenses = (
        Expense.objects.filter(user=user, date__gte=week_start, date__lte=today)
        .aggregate(t=Sum("amount"))["t"] or Decimal("0")
    )

    # Top categorías de gastos (semana)
    top_categories = list(
        Expense.objects.filter(user=user, date__gte=week_start, date__lte=today)
        .values("category")
        .annotate(total=Sum("amount"))
        .order_by("-total")[:5]
    )

    # Balance total histórico
    total_income   = get_total_income(user)
    total_expenses = get_total_expenses(user)
    balance        = total_income - total_expenses

    # Metas
    from dashboard.services import get_goals_with_progress
    goals = list(get_goals_with_progress(user))

    # Presupuestos
    budgets_data = []
    try:
        from budgets.services import get_current_month_budgets
        budgets_data = get_current_month_budgets(user)
    except Exception:
        pass

    return {
        "week_start":     week_start.strftime("%d/%m/%Y"),
        "week_end":       week_end.strftime("%d/%m/%Y"),
        "week_income":    week_income,
        "week_expenses":  week_expenses,
        "balance":        balance,
        "top_categories": top_categories,
        "goals":          goals,
        "budgets_data":   budgets_data,
        "app_url":        getattr(settings, "APP_BASE_URL", "http://localhost:8000"),
        "user":           user,
    }


def send_weekly_summary(user) -> bool:
    """
    Envía el resumen semanal a un usuario.
    Retorna True si se envió, False si hubo error o el usuario no tiene email.
    """
    if not user.email:
        logger.info("Usuario %s sin email, omitiendo resumen semanal", user.id)
        return False

    try:
        context      = _get_week_data(user)
        html_message = render_to_string("core/email/weekly_summary.html", context)
        plain_message = strip_tags(html_message)

        send_mail(
            subject=f"📊 Tu resumen semanal — Finance App",
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        logger.info("Resumen semanal enviado a usuario %s (%s)", user.id, user.email)
        return True

    except Exception as e:
        logger.error("Error enviando resumen a usuario %s: %s", user.id, e, exc_info=True)
        return False


def send_all_weekly_summaries() -> dict:
    """
    Envía el resumen semanal a todos los usuarios activos con email verificado.
    Retorna resumen: {sent, skipped, errors}.
    """
    from django.contrib.auth import get_user_model
    User = get_user_model()

    users   = User.objects.filter(is_active=True, email_verified=True).exclude(email="")
    sent    = 0
    skipped = 0
    errors  = 0

    for user in users:
        try:
            ok = send_weekly_summary(user)
            if ok:
                sent += 1
            else:
                skipped += 1
        except Exception as e:
            logger.error("Error inesperado enviando resumen a usuario %s: %s", user.id, e)
            errors += 1

    logger.info("Resúmenes semanales: %d enviados, %d omitidos, %d errores", sent, skipped, errors)
    return {"sent": sent, "skipped": skipped, "errors": errors}
