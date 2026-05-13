# recurring/views.py
import logging
from django.contrib.auth.decorators import login_required
from datetime import date
from django.shortcuts import render, redirect, get_object_or_404
from income.models import Income
from expenses.models import Expense
from core.utils import invalidate_dashboard_cache
from django.contrib import messages

from .models import RecurringTransaction
from .forms import RecurringTransactionForm
from .services import process_recurring_for_user

logger = logging.getLogger(__name__)


@login_required
def recurring_list(request):
    items = RecurringTransaction.objects.filter(user=request.user)
    return render(request, "recurring/recurring_list.html", {"items": items})


@login_required
def recurring_create(request):
    if request.method == "POST":
        form = RecurringTransactionForm(request.POST)
        if form.is_valid():
            rt = form.save(commit=False)
            rt.user = request.user
            rt.save()
            messages.success(request, f"Transacción recurrente '{rt.name}' creada.")
            return redirect("recurring:list")
    else:
        form = RecurringTransactionForm()
    return render(request, "recurring/recurring_form.html", {"form": form, "action": "Crear"})


@login_required
def recurring_edit(request, pk):
    rt = get_object_or_404(RecurringTransaction, pk=pk, user=request.user)
    if request.method == "POST":
        form = RecurringTransactionForm(request.POST, instance=rt)
        if form.is_valid():
            form.save()
            messages.success(request, f"'{rt.name}' actualizada.")
            return redirect("recurring:list")
    else:
        form = RecurringTransactionForm(instance=rt)
    return render(request, "recurring/recurring_form.html", {"form": form, "action": "Editar", "rt": rt})


@login_required
def recurring_delete(request, pk):
    rt = get_object_or_404(RecurringTransaction, pk=pk, user=request.user)
    if request.method == "POST":
        name = rt.name
        rt.delete()
        messages.success(request, f"'{name}' eliminada.")
        return redirect("recurring:list")
    return render(request, "recurring/recurring_confirm_delete.html", {"rt": rt})


@login_required
def recurring_run_now(request, pk):
    """Genera manualmente la transacción recurrente ahora (para pruebas)."""
    rt = get_object_or_404(RecurringTransaction, pk=pk, user=request.user)

    try:
        today = date.today()
        if rt.type == "income":
            Income.objects.create(
                user=request.user, amount=rt.amount,
                category=rt.category,
                description=f"{rt.name} (recurrente — manual)",
                date=today,
            )
        else:
            Expense.objects.create(
                user=request.user, amount=rt.amount,
                category=rt.category,
                description=f"{rt.name} (recurrente — manual)",
                date=today,
            )
        rt.last_run = today
        rt.save(update_fields=["last_run"])
        invalidate_dashboard_cache(request.user)
        messages.success(request, f"'{rt.name}' generada manualmente.")
    except Exception as e:
        logger.error("Error en run_now para recurrente %s: %s", pk, e, exc_info=True)
        messages.error(request, "Error al generar la transacción.")

    return redirect("recurring:list")
