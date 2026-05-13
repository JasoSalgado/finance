# budgets/views.py
import logging
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone

from .models import Budget
from .forms import BudgetForm
from .services import get_budgets_with_spending
from core.utils import invalidate_dashboard_cache

logger = logging.getLogger(__name__)

MONTH_NAMES = {
    1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
    5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
    9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre",
}


@login_required
def budget_list(request):
    now   = timezone.now()
    month = int(request.GET.get("month", now.month))
    year  = int(request.GET.get("year",  now.year))

    budgets_data = get_budgets_with_spending(request.user, month, year)

    return render(request, "budgets/budget_list.html", {
        "budgets_data": budgets_data,
        "month":        month,
        "year":         year,
        "month_name":   MONTH_NAMES.get(month, month),
        "prev_month":   month - 1 if month > 1 else 12,
        "prev_year":    year if month > 1 else year - 1,
        "next_month":   month + 1 if month < 12 else 1,
        "next_year":    year if month < 12 else year + 1,
    })


@login_required
def budget_create(request):
    if request.method == "POST":
        form = BudgetForm(request.POST)
        if form.is_valid():
            # Verificar que no exista ya ese presupuesto
            exists = Budget.objects.filter(
                user=request.user,
                category=form.cleaned_data["category"],
                month=form.cleaned_data["month"],
                year=form.cleaned_data["year"],
            ).exists()
            if exists:
                form.add_error("category", "Ya tienes un presupuesto para esa categoría en ese mes.")
            else:
                budget = form.save(commit=False)
                budget.user = request.user
                budget.save()
                invalidate_dashboard_cache(request.user)
                messages.success(request, f"Presupuesto '{budget.category}' creado correctamente.")
                return redirect("budgets:list")
    else:
        now  = timezone.now()
        form = BudgetForm(initial={"month": now.month, "year": now.year})

    return render(request, "budgets/budget_form.html", {"form": form, "action": "Crear"})


@login_required
def budget_edit(request, pk):
    budget = get_object_or_404(Budget, pk=pk, user=request.user)

    if request.method == "POST":
        form = BudgetForm(request.POST, instance=budget)
        if form.is_valid():
            form.save()
            invalidate_dashboard_cache(request.user)
            messages.success(request, f"Presupuesto '{budget.category}' actualizado.")
            return redirect("budgets:list")
    else:
        form = BudgetForm(instance=budget)

    return render(request, "budgets/budget_form.html", {"form": form, "action": "Editar", "budget": budget})


@login_required
def budget_delete(request, pk):
    budget = get_object_or_404(Budget, pk=pk, user=request.user)
    if request.method == "POST":
        category = budget.category
        budget.delete()
        invalidate_dashboard_cache(request.user)
        messages.success(request, f"Presupuesto '{category}' eliminado.")
        return redirect("budgets:list")
    return render(request, "budgets/budget_confirm_delete.html", {"budget": budget})
