# apps/expenses/views.py
"""
Vistas de gastos.

Incluye:
- Listado con filtros (fecha, categoría, búsqueda), totales, paginación y exportación CSV.
- Creación, actualización y eliminación con validaciones robustas.
"""

import csv
import logging
from decimal import Decimal
from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db import transaction
from django.db.models import Sum, Q
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404

from .forms import ExpenseForm
from .models import Expense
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
def expense_list(request):
    """
    Lista paginada de gastos del usuario con filtros y totales.

    Filtros soportados (GET):
    - month: mes numérico (1-12)
    - year: año (ej. 2024)
    - category: categoría exacta
    - q: búsqueda en descripción/categoría
    """
    try:
        expenses_queryset = Expense.objects.filter(user=request.user).order_by(
            "-date", "-created_at"
        )

        expenses_queryset = apply_standard_filters(expenses_queryset, request)

        # Totales
        total_expenses = expenses_queryset.aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        # Años disponibles
        years = list(
            Expense.objects.filter(user=request.user)
            .values_list('date__year', flat=True)
            .distinct()
            .order_by('date__year')
        )

        # Categorías disponibles
        categories = (
            Expense.objects.filter(user=request.user)
            .values_list("category", flat=True)
            .distinct()
            .order_by("category")
        )

        # Paginación
        page = request.GET.get("page", 1)
        paginator = Paginator(expenses_queryset, ITEMS_PER_PAGE)

        try:
            expenses = paginator.page(page)
        except PageNotAnInteger:
            expenses = paginator.page(1)
            logger.warning("Página inválida solicitada en expense_list: %s", page)
        except EmptyPage:
            expenses = paginator.page(paginator.num_pages)
            logger.warning("Página fuera de rango en expense_list: %s", page)

        context = {
            "expenses": expenses,
            "total_expenses": total_expenses,
            "total_count": paginator.count,
            "years": years,
            "months": list(range(1, 13)),  # [1, 2, 3, ..., 12]
            "categories": categories,
        }
        return render(request, "expenses/expense_list.html", context)

    except Exception as exc:
        logger.error(
            "Error al listar gastos para usuario %s: %s",
            request.user.id,
            exc,
            exc_info=True,
        )
        add_error_message(request)
        return render(
            request,
            "expenses/expense_list.html",
            {"expenses": [], "error": True},
        )


@login_required
def expense_export_csv(request):
    """
    Exporta los gastos del usuario autenticado a un archivo CSV.
    Respeta los mismos filtros que la vista expense_list.
    """
    expenses_queryset = Expense.objects.filter(user=request.user).order_by(
        "-date", "-created_at"
    )

    expenses_queryset = apply_standard_filters(expenses_queryset, request)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="gastos.csv"'

    writer = csv.writer(response)
    writer.writerow(["Monto", "Categoría", "Descripción", "Fecha"])

    for e in expenses_queryset:
        writer.writerow([e.amount, e.category, e.description, e.date])

    return response


@login_required
def expense_export_pdf(request):
    """
    Exporta gastos a PDF con diseño elegante.
    Respeta los mismos filtros que la vista expense_list.
    """
    expenses_queryset = Expense.objects.filter(user=request.user).order_by(
        "-date", "-created_at"
    )

    expenses_queryset = apply_standard_filters(expenses_queryset, request)

    # Convertir a lista para evitar problemas de ORM
    expenses_list = list(expenses_queryset)
    total_expenses = sum(e.amount for e in expenses_list) if expenses_list else Decimal('0')

    context = {
        'user': request.user,
        'expenses': expenses_list,
        'total_expenses': total_expenses,
        'report_date': datetime.now().strftime('%d de %B de %Y'),
    }

    # Renderizar HTML
    html_string = render(request, 'expenses/expenses_report_pdf.html', context).content

    # Convertir a PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="gastos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf"'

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
def expense_create(request):
    """
    Crea un nuevo gasto para el usuario autenticado.

    Validaciones adicionales:
    - Monto positivo y dentro del límite máximo.
    - Fecha no futura.
    """
    if request.method == "POST":
        form = ExpenseForm(request.POST)

        try:
            if form.is_valid():
                amount = form.cleaned_data.get("amount")
                date_value = form.cleaned_data.get("date")

                is_valid_amount, amount_error = validate_amount(
                    amount=amount,
                    max_amount=Decimal(str(MAX_TRANSACTION_AMOUNT)),
                    field_name="monto del gasto",
                )
                if not is_valid_amount:
                    form.add_error("amount", amount_error)
                    logger.warning(
                        "Monto inválido en creación de gasto: %s - Usuario %s",
                        amount,
                        request.user.id,
                    )
                    add_error_message(request, amount_error)
                    return render(
                        request,
                        "expenses/expense_form.html",
                        {"form": form},
                    )

                is_valid_date, date_error = validate_date(
                    date_value=date_value,
                    allow_future=False,
                    field_name="fecha del gasto",
                )
                if not is_valid_date:
                    form.add_error("date", date_error)
                    logger.warning(
                        "Fecha inválida en creación de gasto: %s - Usuario %s",
                        date_value,
                        request.user.id,
                    )
                    add_error_message(request, date_error)
                    return render(
                        request,
                        "expenses/expense_form.html",
                        {"form": form},
                    )

                expense = form.save(commit=False)
                expense.user = request.user
                expense.save()

                log_user_action(
                    user=request.user,
                    action="CREATE",
                    obj_type="Expense",
                    obj_id=expense.id,
                    description=f"Gasto creado: ${amount} - {expense.description[:50]}",
                )

                logger.info(
                    "Gasto creado exitosamente - ID: %s, Usuario: %s, Monto: %s",
                    expense.id,
                    request.user.id,
                    amount,
                )

                add_success_message(request, "Gasto", "created")
                invalidate_dashboard_cache(request.user)
                return redirect("expenses:list")

            logger.warning(
                "Formulario de gasto inválido para usuario %s: %s",
                request.user.id,
                form.errors.as_json(),
            )
            add_error_message(
                request,
                "Por favor corrige los errores en el formulario.",
            )

        except Exception as exc:
            logger.error(
                "Error al crear gasto para usuario %s: %s",
                request.user.id,
                exc,
                exc_info=True,
            )
            add_error_message(
                request,
                "Error al crear el gasto. Por favor verifica los datos e intenta de nuevo.",
            )
            return render(request, "expenses/expense_form.html", {"form": form})

    else:
        form = ExpenseForm()

    return render(request, "expenses/expense_form.html", {"form": form})


@login_required
@transaction.atomic
def expense_update(request, pk):
    """
    Actualiza un gasto existente del usuario.

    - Verifica que el gasto pertenezca al usuario.
    - Aplica las mismas validaciones que en la creación.
    """
    try:
        expense = get_object_or_404(Expense, pk=pk, user=request.user)
    except Expense.DoesNotExist:
        logger.warning(
            "Intento de acceso a gasto inexistente o sin permisos - ID: %s, Usuario: %s",
            pk,
            request.user.id,
        )
        add_error_message(request, "Gasto no encontrado o sin permisos.")
        return redirect("expenses:list")

    if request.method == "POST":
        form = ExpenseForm(request.POST, instance=expense)

        try:
            if form.is_valid():
                amount = form.cleaned_data.get("amount")
                date_value = form.cleaned_data.get("date")

                is_valid_amount, amount_error = validate_amount(
                    amount=amount,
                    field_name="monto del gasto",
                )
                if not is_valid_amount:
                    form.add_error("amount", amount_error)
                    add_error_message(request, amount_error)
                    return render(
                        request,
                        "expenses/expense_form.html",
                        {"form": form, "expense": expense, "is_update": True},
                    )

                is_valid_date, date_error = validate_date(
                    date_value=date_value,
                    allow_future=False,
                )
                if not is_valid_date:
                    form.add_error("date", date_error)
                    add_error_message(request, date_error)
                    return render(
                        request,
                        "expenses/expense_form.html",
                        {"form": form, "expense": expense, "is_update": True},
                    )

                old_amount = expense.amount
                updated_expense = form.save()

                log_user_action(
                    user=request.user,
                    action="UPDATE",
                    obj_type="Expense",
                    obj_id=expense.id,
                    description=f"Monto anterior: ${old_amount}, Nuevo: ${amount}",
                )

                logger.info(
                    "Gasto actualizado - ID: %s, Usuario: %s",
                    expense.id,
                    request.user.id,
                )

                add_success_message(request, "Gasto", "updated")
                invalidate_dashboard_cache(request.user)
                return redirect("expenses:list")

            logger.warning(
                "Formulario de actualización de gasto inválido - Usuario: %s, Gasto: %s",
                request.user.id,
                pk,
            )
            add_error_message(request, "Por favor corrige los errores.")

        except Exception as exc:
            logger.error(
                "Error al actualizar gasto %s para usuario %s: %s",
                pk,
                request.user.id,
                exc,
                exc_info=True,
            )
            add_error_message(request)

    else:
        form = ExpenseForm(instance=expense)

    return render(
        request,
        "expenses/expense_form.html",
        {"form": form, "expense": expense, "is_update": True},
    )


@login_required
@transaction.atomic
def expense_delete(request, pk):
    """
    Elimina un gasto del usuario con confirmación previa.

    - Verifica propiedad del gasto.
    - Registra la acción en logs.
    """
    try:
        expense = get_object_or_404(Expense, pk=pk, user=request.user)
    except Expense.DoesNotExist:
        logger.warning(
            "Intento de eliminar gasto inexistente - ID: %s, Usuario: %s",
            pk,
            request.user.id,
        )
        add_error_message(request, "Gasto no encontrado.")
        return redirect("expenses:list")

    if request.method == "POST":
        try:
            amount = expense.amount
            description = expense.description

            expense.delete()

            log_user_action(
                user=request.user,
                action="DELETE",
                obj_type="Expense",
                obj_id=pk,
                description=f"${amount} - {description[:50]}",
            )

            logger.info(
                "Gasto eliminado - ID: %s, Usuario: %s",
                pk,
                request.user.id,
            )
            add_success_message(request, "Gasto", "deleted")
            invalidate_dashboard_cache(request.user)

        except Exception as exc:
            logger.error(
                "Error al eliminar gasto %s: %s",
                pk,
                exc,
                exc_info=True,
            )
            add_error_message(request)

        return redirect("expenses:list")

    return render(request, "expenses/expense_confirm_delete.html", {"expense": expense})
