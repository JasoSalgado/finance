# apps/goals/views.py
"""
Vistas de metas financieras (Goals)

Este archivo ahora:
- NO contiene validaciones complejas
- NO calcula progreso manualmente
- NO duplica lógica de negocio
- Usa formularios profesionales con validaciones integradas
- Usa servicios cuando corresponde
"""

import logging
from decimal import Decimal
from datetime import date

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum, Max
from django.contrib import messages

from .models import Goal, GoalContribution
from .forms import GoalForm, GoalContributionForm
from .services import get_goal_progress, add_contribution
from django.core.exceptions import ValidationError
from core.utils import (
    log_user_action,
    add_success_message,
    add_error_message,
    invalidate_dashboard_cache,
)

logger = logging.getLogger(__name__)


# ============================================================
# 1. LISTA DE METAS
# ============================================================

@login_required
def goal_list(request):
    try:
        goals = Goal.objects.filter(user=request.user).order_by("-id")

        # Calcular progreso usando servicio
        for g in goals:
            g.progress = get_goal_progress(g)

        # ============================
        # NOTIFICACIONES
        # ============================
        notifications = []

        for g in goals:
            if g.progress >= 100:
                notifications.append(f"🎉 ¡Has completado la meta '{g.title}'!")
            elif g.progress >= 80:
                notifications.append(f"⚠️ La meta '{g.title}' está al {g.progress:.2f}%. ¡Ya casi!")

        return render(request, "goals/goal_list.html", {
            "goals": goals,
            "total_goals": goals.count(),
            "notifications": notifications,
        })

    except Exception as e:
        logger.error(f"Error en goal_list: {e}", exc_info=True)
        add_error_message(request, "Error al cargar las metas.")
        return render(request, "goals/goal_list.html", {"goals": [], "error": True})



# ============================================================
# 2. CREAR META
# ============================================================

@login_required
@transaction.atomic
def goal_create(request):
    """
    Crea una nueva meta usando GoalForm (validaciones integradas).
    """
    if request.method == "POST":
        form = GoalForm(request.POST)

        if form.is_valid():
            try:
                goal = form.save(commit=False)
                goal.user = request.user
                goal.current_amount = Decimal("0.00")
                goal.save()

                log_user_action(
                    user=request.user,
                    action="CREATE",
                    obj_type="Goal",
                    obj_id=goal.id,
                    description=f"Meta creada: {goal.title}"
                )

                add_success_message(request, "Meta", "created")
                invalidate_dashboard_cache(request.user)
                return redirect("goals:list")

            except Exception as e:
                logger.error(f"Error creando meta: {e}", exc_info=True)
                add_error_message(request, "No se pudo crear la meta.")

    else:
        form = GoalForm()

    return render(request, "goals/goal_form.html", {"form": form})


# ============================================================
# 3. EDITAR META
# ============================================================

@login_required
@transaction.atomic
def goal_edit(request, pk):
    """
    Edita una meta existente usando GoalForm.
    """
    goal = get_object_or_404(Goal, pk=pk, user=request.user)

    if request.method == "POST":
        form = GoalForm(request.POST, instance=goal)

        if form.is_valid():
            try:
                updated_goal = form.save()

                log_user_action(
                    user=request.user,
                    action="UPDATE",
                    obj_type="Goal",
                    obj_id=goal.id,
                    description=f"Meta actualizada: {goal.title}"
                )

                add_success_message(request, "Meta", "updated")
                invalidate_dashboard_cache(request.user)
                return redirect("goals:list")

            except Exception as e:
                logger.error(f"Error editando meta {pk}: {e}", exc_info=True)
                add_error_message(request, "No se pudo actualizar la meta.")

    else:
        form = GoalForm(instance=goal)

    return render(request, "goals/goal_form.html", {
        "form": form,
        "goal": goal,
        "is_update": True,
    })


# ============================================================
# 4. ELIMINAR META
# ============================================================

@login_required
@transaction.atomic
def goal_delete(request, pk):
    """
    Elimina una meta y sus contribuciones asociadas.
    """
    goal = get_object_or_404(Goal, pk=pk, user=request.user)
    contributions_count = goal.contributions.count()

    if request.method == "POST":
        try:
            title = goal.title
            saved_amount = goal.current_amount

            goal.contributions.all().delete()
            goal.delete()

            log_user_action(
                user=request.user,
                action="DELETE",
                obj_type="Goal",
                obj_id=pk,
                description=f"Meta eliminada: {title} (${saved_amount})"
            )

            add_success_message(request, "Meta", "deleted")
            invalidate_dashboard_cache(request.user)
            return redirect("goals:list")

        except Exception as e:
            logger.error(f"Error eliminando meta {pk}: {e}", exc_info=True)
            add_error_message(request, "No se pudo eliminar la meta.")

    return render(request, "goals/goal_confirm_delete.html", {
        "goal": goal,
        "contributions_count": contributions_count,
        "has_contributions": contributions_count > 0,
    })


# ============================================================
# 5. APORTAR A META
# ============================================================

@login_required
@transaction.atomic
def goal_contribute(request, pk):
    """
    Registra una contribución usando GoalContributionForm.
    """
    goal = get_object_or_404(Goal, pk=pk, user=request.user)

    if request.method == "POST":
        form = GoalContributionForm(request.POST, initial={"goal_instance": goal})

        if form.is_valid():
            amount = form.cleaned_data.get("amount")
            date_value = form.cleaned_data.get("date")
            try:
                # Usar el servicio centralizado para mantener consistencia
                contribution = add_contribution(goal=goal, amount=amount, date=date_value, allow_exceed=True)

                log_user_action(
                    user=request.user,
                    action="CREATE",
                    obj_type="GoalContribution",
                    obj_id=contribution.id,
                    description=f"Aportación de ${contribution.amount} a {goal.title}"
                )

                # Mostrar advertencia si el formulario la generó
                warning = form.cleaned_data.get("_exceeds_warning")
                if warning:
                    messages.warning(request, warning)

                add_success_message(request, "Aportación", "created")
                invalidate_dashboard_cache(request.user)
                return redirect("goals:list")

            except ValidationError as ve:
                logger.warning("Contribución inválida: %s", ve)
                add_error_message(request, str(ve))
            except Exception as e:
                logger.error(f"Error registrando contribución: {e}", exc_info=True)
                add_error_message(request, "No se pudo registrar la contribución.")

    else:
        form = GoalContributionForm(initial={"goal_instance": goal})

    remaining = max(Decimal("0.00"), goal.target_amount - goal.current_amount)
    progress = get_goal_progress(goal)

    return render(request, "goals/goal_contribute.html", {
        "form": form,
        "goal": goal,
        "remaining": remaining,
        "progress": progress,
    })


# ============================================================
# 6. LISTA DE APORTACIONES
# ============================================================

@login_required
def goal_contributions_list(request, pk):
    """
    Lista de aportaciones + gráfica SVG sin JS.
    """
    goal = get_object_or_404(Goal, pk=pk, user=request.user)

    contributions = GoalContribution.objects.filter(goal=goal).order_by("date")
    total_contributions = contributions.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    # Calcular estadísticas
    avg_contribution = Decimal("0.00")
    max_contribution = Decimal("0.00")
    
    if contributions.exists():
        count = contributions.count()
        avg_contribution = total_contributions / count if count > 0 else Decimal("0.00")
        max_contribution = contributions.aggregate(max=Max("amount"))["max"] or Decimal("0.00")

    # Gráfica sin JS con mejor escalado
    chart_data = []
    max_height = 200

    if contributions:
        max_amount = float(max_contribution)

        for i, c in enumerate(contributions):
            if max_amount > 0:
                height = int((float(c.amount) / max_amount) * max_height)
            else:
                height = max_height
            chart_data.append({
                "x": 10 + i * 50,
                "y": 280 - height,
                "height": height,
                "amount": float(c.amount),
                "amount_formatted": f"{float(c.amount):.2f}",
                "date": c.date.strftime("%d/%m"),
            })

    return render(request, "goals/goal_contributions_list.html", {
        "goal": goal,
        "contributions": contributions,
        "total_contributions": total_contributions,
        "avg_contribution": avg_contribution,
        "max_contribution": max_contribution,
        "chart_data": chart_data,
    })


# ============================================================
# 7. EXPORTAR PDF
# ============================================================

@login_required
def goal_contributions_pdf(request, pk):
    """
    Exporta las contribuciones a PDF.
    """
    from django.http import HttpResponse
    from django.template.loader import get_template
    from xhtml2pdf import pisa

    goal = get_object_or_404(Goal, pk=pk, user=request.user)
    contributions = GoalContribution.objects.filter(goal=goal).order_by("date")

    template = get_template("goals/goal_contributions_pdf.html")
    html = template.render({
        "goal": goal,
        "contributions": contributions,
        "total_contributions": contributions.aggregate(total=Sum("amount"))["total"] or 0,
        "generated_date": date.today(),
        "user": request.user,
    })

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="contribuciones_{goal.title}.pdf"'

    pisa_status = pisa.CreatePDF(html, dest=response)

    if pisa_status.err:
        add_error_message(request, "Error al generar el PDF.")
        return redirect("goals:contributions", pk=pk)

    return response
