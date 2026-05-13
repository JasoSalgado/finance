# apps/income/views.py
"""
Vistas de ingresos.

Incluye:
- Listado con filtros (fecha, categoría, búsqueda), totales, paginación y exportación CSV.
- Creación, actualización y eliminación con validaciones robustas.
- Datos agregados para gráficos (ingresos vs gastos).
"""

import csv
import logging
from decimal import Decimal
from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db import transaction
from django.db.models import Sum, Q
from django.db.models.functions import TruncMonth
from django.http import HttpResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404

from .forms import IncomeForm
from .models import Income
from expenses.models import Expense
from core.constants import ITEMS_PER_PAGE, MAX_TRANSACTION_AMOUNT
from core.utils import (
    validate_amount,
    validate_date,
    log_user_action,
    add_success_message,
    add_error_message,
    invalidate_dashboard_cache,
    apply_standard_filters,
)

logger = logging.getLogger(__name__)




@login_required
def income_list(request):
    """
    Lista paginada de ingresos del usuario con filtros y totales.

    Filtros soportados (GET):
    - month: mes numérico (1-12)
    - year: año (ej. 2024)
    - category: categoría exacta
    - q: búsqueda en descripción/categoría
    """
    try:
        incomes_queryset = Income.objects.filter(user=request.user).order_by(
            "-date", "-created_at"
        )

        # Filtros
        incomes_queryset = apply_standard_filters(incomes_queryset, request)

        # Totales
        total_income = incomes_queryset.aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        # Años disponibles
        years = list(
            Income.objects.filter(user=request.user)
            .values_list('date__year', flat=True)
            .distinct()
            .order_by('date__year')
        )

        # Categorías disponibles
        categories = (
            Income.objects.filter(user=request.user)
            .exclude(category="")
            .values_list("category", flat=True)
            .distinct()
            .order_by("category")
        )

        # Paginación
        page = request.GET.get("page", 1)
        paginator = Paginator(incomes_queryset, ITEMS_PER_PAGE)

        try:
            incomes = paginator.page(page)
        except PageNotAnInteger:
            incomes = paginator.page(1)
            logger.warning("Página inválida solicitada en income_list: %s", page)
        except EmptyPage:
            incomes = paginator.page(paginator.num_pages)
            logger.warning("Página fuera de rango en income_list: %s", page)

        # Datos para gráfico (ingresos vs gastos por mes)
        income_monthly = (
            Income.objects.filter(user=request.user)
            .annotate(month=TruncMonth("date"))
            .values("month")
            .annotate(total=Sum("amount"))
            .order_by("month")
        )

        expense_monthly = (
            Expense.objects.filter(user=request.user)
            .annotate(month=TruncMonth("date"))
            .values("month")
            .annotate(total=Sum("amount"))
            .order_by("month")
        )

        context = {
            "incomes": incomes,
            "total_income": total_income,
            "total_count": paginator.count,
            "years": years,
            "months": list(range(1, 13)),  # [1, 2, 3, ..., 12]
            "categories": categories,
            "income_monthly": list(income_monthly),
            "expense_monthly": list(expense_monthly),
        }
        return render(request, "income/income_list.html", context)

    except Exception as exc:
        logger.error(
            "Error al listar ingresos para usuario %s: %s",
            request.user.id,
            exc,
            exc_info=True,
        )
        add_error_message(
            request,
            "Error al cargar la lista de ingresos. Por favor intenta de nuevo.",
        )
        return render(
            request,
            "income/income_list.html",
            {
                "incomes": [],
                "total_income": Decimal("0.00"),
                "error": True,
            },
        )


@login_required
def income_export_csv(request):
    """
    Exporta los ingresos del usuario autenticado a un archivo CSV.
    Respeta los mismos filtros que la vista income_list.
    """
    incomes_queryset = Income.objects.filter(user=request.user).order_by(
        "-date", "-created_at"
    )

    incomes_queryset = apply_standard_filters(incomes_queryset, request)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="ingresos.csv"'

    writer = csv.writer(response)
    writer.writerow(["Monto", "Categoría", "Descripción", "Fecha"])

    for i in incomes_queryset:
        writer.writerow([i.amount, i.category, i.description, i.date])

    return response


@login_required
def income_export_pdf(request):
    """
    Exporta ingresos a PDF con diseño elegante.
    Respeta los mismos filtros que la vista income_list.
    """
    incomes_queryset = Income.objects.filter(user=request.user).order_by(
        "-date", "-created_at"
    )

    incomes_queryset = apply_standard_filters(incomes_queryset, request)

    # Convertir a lista para evitar problemas de ORM
    incomes_list = list(incomes_queryset)
    total_income = sum(i.amount for i in incomes_list) if incomes_list else Decimal('0')

    context = {
        'user': request.user,
        'incomes': incomes_list,
        'total_income': total_income,
        'report_date': datetime.now().strftime('%d de %B de %Y'),
    }

    # Renderizar HTML
    html_string = render(request, 'income/income_report_pdf.html', context).content

    # Convertir a PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="ingresos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf"'

    try:
        from xhtml2pdf import pisa
        from io import BytesIO

        result = pisa.pisaDocument(BytesIO(html_string), response)
        if result.err:
            return HttpResponse('Error generando PDF', status=400)
    except ImportError:
        return HttpResponse('xhtml2pdf no está instalado', status=400)

    return response


@login_required
@transaction.atomic
def income_create(request):
    """
    Crea un nuevo ingreso para el usuario autenticado.

    Validaciones adicionales:
    - Monto positivo y dentro del límite máximo.
    - Fecha no futura.
    """
    if request.method == "POST":
        form = IncomeForm(request.POST)

        try:
            if form.is_valid():
                income = form.save(commit=False)
                income.user = request.user
                income.save()

                amount = income.amount

                log_user_action(
                    user=request.user,
                    action="CREATE",
                    obj_type="Income",
                    obj_id=income.id,
                    description=f"Ingreso creado: ${amount} - {income.description[:50]}",
                )

                logger.info(
                    "Ingreso creado exitosamente - ID: %s, Usuario: %s, Monto: %s",
                    income.id,
                    request.user.id,
                    amount,
                )

                add_success_message(request, "Ingreso", "created")
                invalidate_dashboard_cache(request.user)
                return redirect("income:list")

            logger.warning(
                "Formulario de ingreso inválido para usuario %s: %s",
                request.user.id,
                form.errors.as_json(),
            )
            add_error_message(
                request,
                "Por favor corrige los errores en el formulario.",
            )

        except Exception as exc:
            logger.error(
                "Error al crear ingreso para usuario %s: %s",
                request.user.id,
                exc,
                exc_info=True,
            )
            add_error_message(
                request,
                "Error al crear el ingreso. Por favor verifica los datos e intenta de nuevo.",
            )
            return render(request, "income/income_form.html", {"form": form})

    else:
        form = IncomeForm()

    return render(request, "income/income_form.html", {"form": form})


@login_required
@transaction.atomic
def income_update(request, pk):
    """
    Actualiza un ingreso existente del usuario.

    - Verifica que el ingreso pertenezca al usuario.
    - Aplica las mismas validaciones que en la creación.
    """
    try:
        income = get_object_or_404(Income, pk=pk, user=request.user)
    except Http404:
        logger.warning(
            "Intento de acceso a ingreso inexistente o sin permisos - ID: %s, Usuario: %s",
            pk,
            request.user.id,
        )
        add_error_message(request, "Ingreso no encontrado o sin permisos.")
        return redirect("income:list")

    if request.method == "POST":
        form = IncomeForm(request.POST, instance=income)


        try:
            if form.is_valid():
                old_amount = income.amount
                updated_income = form.save()

                log_user_action(
                    user=request.user,
                    action="UPDATE",
                    obj_type="Income",
                    obj_id=income.id,
                    description=f"Monto anterior: ${old_amount}, Nuevo: ${updated_income.amount}",
                )

                logger.info(
                    "Ingreso actualizado - ID: %s, Usuario: %s",
                    income.id,
                    request.user.id,
                )

                add_success_message(request, "Ingreso", "updated")
                invalidate_dashboard_cache(request.user)
                return redirect("income:list")

            logger.warning(
                "Formulario de actualización de ingreso inválido - Usuario: %s, Ingreso: %s",
                request.user.id,
                pk,
            )
            add_error_message(request, "Por favor corrige los errores.")

        except Exception as exc:
            logger.error(
                "Error al actualizar ingreso %s: %s",
                pk,
                exc,
                exc_info=True,
            )
            add_error_message(request)

    else:
        form = IncomeForm(instance=income)

    return render(
        request,
        "income/income_form.html",
        {"form": form, "income": income, "is_update": True},
    )


@login_required
@transaction.atomic
def income_delete(request, pk):
    """
    Elimina un ingreso del usuario con confirmación previa.

    - Verifica propiedad del ingreso.
    - Registra la acción en logs.
    """
    try:
        income = get_object_or_404(Income, pk=pk, user=request.user)
    except Income.DoesNotExist:
        logger.warning(
            "Intento de eliminar ingreso inexistente - ID: %s, Usuario: %s",
            pk,
            request.user.id,
        )
        add_error_message(request, "Ingreso no encontrado.")
        return redirect("income:list")

    if request.method == "POST":
        try:
            amount = income.amount
            description = income.description

            income.delete()

            log_user_action(
                user=request.user,
                action="DELETE",
                obj_type="Income",
                obj_id=pk,
                description=f"${amount} - {description[:50]}",
            )

            logger.info(
                "Ingreso eliminado - ID: %s, Usuario: %s",
                pk,
                request.user.id,
            )
            add_success_message(request, "Ingreso", "deleted")
            invalidate_dashboard_cache(request.user)

        except Exception as exc:
            logger.error(
                "Error al eliminar ingreso %s: %s",
                pk,
                exc,
                exc_info=True,
            )
            add_error_message(request)

        return redirect("income:list")

    return render(request, "income/income_confirm_delete.html", {"income": income})
