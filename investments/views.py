# apps/investments/views.py
"""
Vistas de inversiones en Bitcoin (BTC)

Este archivo ahora:
- NO contiene lógica de negocio
- NO contiene validaciones complejas
- NO calcula métricas manualmente
- NO duplica lógica de services.py

Su responsabilidad es:
- Orquestar formularios
- Llamar a services.py
- Manejar errores globales
- Renderizar templates
"""

import logging
import csv
from datetime import datetime
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db import transaction
from django.contrib import messages
from django.db.models import Q, Sum
from django.http import HttpResponse

from .models import BitcoinTransaction, BitcoinMarketPrice
from .forms import BitcoinTransactionForm
from .services import (
    create_btc_transaction,
    fetch_and_store_btc_price,
    get_portfolio_metrics,
    get_filtered_transactions,
    analyze_btc_transactions,
    generate_portfolio_analysis,
)
from core.utils import (
    log_user_action,
    add_error_message,
    add_success_message,
    invalidate_dashboard_cache,
)
from core.constants import ITEMS_PER_PAGE

logger = logging.getLogger(__name__)


# ============================================================
# 1. LISTA DE TRANSACCIONES
# ============================================================

@login_required
def btc_list(request):
    """
    Lista paginada de transacciones BTC + metricas + filtros.
    Filtros GET: tx_type, month, year, date_from, date_to, q
    """
    try:

        qs = BitcoinTransaction.objects.filter(
            user=request.user
        ).order_by("-date", "-created_at")

        # Filtros
        tx_type   = request.GET.get("tx_type", "").strip().upper()
        month     = request.GET.get("month", "").strip()
        year      = request.GET.get("year", "").strip()
        date_from = request.GET.get("date_from", "").strip()
        date_to   = request.GET.get("date_to", "").strip()
        q         = request.GET.get("q", "").strip()

        if tx_type in ("BUY", "SELL"):
            qs = qs.filter(transaction_type=tx_type)
        if month:
            qs = qs.filter(date__month=month)
        if year:
            qs = qs.filter(date__year=year)
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        if q:
            qs = qs.filter(
                Q(usd_amount__icontains=q) |
                Q(btc_amount__icontains=q) |
                Q(btc_price_at_transaction__icontains=q)
            )

        totals = qs.aggregate(
            total_usd=Sum("usd_amount"),
            total_btc=Sum("btc_amount"),
            total_commission=Sum("commission_usd"),
        )

        years = list(
            BitcoinTransaction.objects.filter(user=request.user)
            .values_list("date__year", flat=True)
            .distinct()
            .order_by("date__year")
        )

        page = request.GET.get("page", 1)
        paginator = Paginator(qs, ITEMS_PER_PAGE)
        try:
            transactions = paginator.page(page)
        except PageNotAnInteger:
            transactions = paginator.page(1)
        except EmptyPage:
            transactions = paginator.page(paginator.num_pages)

        metrics = get_portfolio_metrics(request.user)

        get_params = request.GET.copy()
        get_params.pop("page", None)

        context = {
            "transactions":       transactions,
            "metrics":            metrics,
            "total_count":        paginator.count,
            "totals":             totals,
            "years":              years,
            "months":             list(range(1, 13)),
            "filter_querystring": get_params.urlencode(),
            "f_tx_type":   tx_type,
            "f_month":     month,
            "f_year":      year,
            "f_date_from": date_from,
            "f_date_to":   date_to,
            "f_q":         q,
            "is_filtered": any([tx_type, month, year, date_from, date_to, q]),
        }

        return render(request, "investments/btc_list.html", context)

    except Exception as e:
        logger.error(
            f"Error crítico en btc_list para usuario {request.user.id}: {e}",
            exc_info=True
        )
        add_error_message(request, "Error al cargar transacciones BTC.")
        return render(request, "investments/btc_list.html", {
            "transactions": [],
            "metrics": {},
            "error": True,
        })


# ============================================================
# 2. CREAR TRANSACCIÓN BTC
# ============================================================

@login_required
@transaction.atomic
def btc_create(request):
    """
    Crea una transacción BTC con tres modos:
    1. USD Automático: ingresa USD, calcula BTC automáticamente
    2. BTC Automático: ingresa BTC, calcula USD automáticamente
    3. Manual: ingresa todos los campos manualmente (sin cálculos automáticos)
    """
    # Obtener el precio actual de BTC
    latest_price = BitcoinMarketPrice.objects.order_by('-fetched_at').first()
    current_btc_price = latest_price.price_usd if latest_price else None
    
    if request.method == "POST":
        # Obtener el modo de entrada seleccionado
        input_mode = request.POST.get('input_mode', 'usd_auto')
        
        form = BitcoinTransactionForm(request.POST, user=request.user, input_mode=input_mode)
        
        # Procesar según el modo de entrada
        post_data = request.POST.copy()
        usd_amount = post_data.get('usd_amount', '').strip()
        btc_amount = post_data.get('btc_amount', '').strip()
        
        # Modo USD Automático: usuario ingresa USD → calcular BTC
        if input_mode == "usd_auto" and usd_amount and (not btc_amount or btc_amount == '0') and current_btc_price:
            try:
                usd_value = Decimal(str(usd_amount))
                calculated_btc = (usd_value / current_btc_price).quantize(Decimal('0.00000001'))
                post_data['btc_amount'] = str(calculated_btc)
                form = BitcoinTransactionForm(post_data, user=request.user, input_mode=input_mode)
            except Exception as e:
                logger.warning(f"Error calculando BTC automáticamente: {e}")
        
        # Modo BTC Automático: usuario ingresa BTC → calcular USD
        elif input_mode == "btc_auto" and btc_amount and (not usd_amount or usd_amount == '0') and current_btc_price:
            try:
                btc_value = Decimal(str(btc_amount))
                calculated_usd = (btc_value * current_btc_price).quantize(Decimal('0.01'))
                post_data['usd_amount'] = str(calculated_usd)
                form = BitcoinTransactionForm(post_data, user=request.user, input_mode=input_mode)
            except Exception as e:
                logger.warning(f"Error calculando USD automáticamente: {e}")
        
        # Modo Manual: sin cálculos automáticos, el usuario completa todos los campos

        if form.is_valid():
            try:
                tx = create_btc_transaction(
                    user=request.user,
                    transaction_type=form.cleaned_data["transaction_type"],
                    usd_amount=form.cleaned_data["usd_amount"],
                    btc_amount=form.cleaned_data["btc_amount"],
                    commission_usd=form.cleaned_data["commission_usd"],
                    btc_price=form.cleaned_data["btc_price_at_transaction"],
                    date=form.cleaned_data["date"],
                )

                # Logging
                log_user_action(
                    user=request.user,
                    action="CREATE",
                    obj_type="BitcoinTransaction",
                    obj_id=tx.id,
                    description=f"{tx.transaction_type}: {tx.btc_amount} BTC @ {tx.btc_price_at_transaction}"
                )

                add_success_message(request, "Transacción", "created")
                invalidate_dashboard_cache(request.user)
                return redirect("investments:list")

            except Exception as e:
                logger.error(
                    f"Error creando transacción BTC: {e}",
                    exc_info=True
                )
                add_error_message(request, str(e))

        else:
            messages.warning(request, "Por favor corrige los errores del formulario.")

    else:
        initial_data = {}
        if current_btc_price:
            initial_data['btc_price_at_transaction'] = current_btc_price
        form = BitcoinTransactionForm(user=request.user, initial=initial_data)

    context = {
        'form': form,
        'current_btc_price': current_btc_price,
    }
    return render(request, "investments/btc_form.html", context)


# ============================================================
# 3. ACTUALIZAR PRECIO BTC
# ============================================================

@login_required
def btc_price_update(request):
    """
    Actualiza el precio actual de BTC desde la API.
    """
    try:
        result = fetch_and_store_btc_price()

        if result:
            messages.success(request, "Precio de BTC actualizado correctamente.")
            log_user_action(
                user=request.user,
                action="UPDATE",
                obj_type="BitcoinPrice",
                obj_id=result.id,
                description="Precio de BTC actualizado desde API"
            )
        else:
            messages.warning(
                request,
                "No se pudo obtener el precio actualizado. Usando último precio conocido."
            )

    except Exception as e:
        logger.error(f"Error al actualizar precio BTC: {e}", exc_info=True)
        messages.error(request, "Error al conectar con el servicio de precios.")

    return redirect("investments:list")


# ============================================================
# 4. ELIMINAR TRANSACCIÓN BTC
# ============================================================

@login_required
@transaction.atomic
def btc_delete(request, pk):
    """
    Elimina una transacción BTC.
    """
    tx = get_object_or_404(BitcoinTransaction, pk=pk, user=request.user)

    if request.method == "POST":
        try:
            tx_type = tx.transaction_type
            btc_amount = tx.btc_amount
            usd_amount = tx.usd_amount

            tx.delete()

            log_user_action(
                user=request.user,
                action="DELETE",
                obj_type="BitcoinTransaction",
                obj_id=pk,
                description=f"{tx_type}: {btc_amount} BTC - ${usd_amount}"
            )

            add_success_message(request, "Transacción", "deleted")
            invalidate_dashboard_cache(request.user)
            return redirect("investments:list")

        except Exception as e:
            logger.error(f"Error eliminando transacción BTC: {e}", exc_info=True)
            add_error_message(request, "No se pudo eliminar la transacción.")

    return render(request, "investments/btc_confirm_delete.html", {"transaction": tx})


# ============================================================
# 5. EXPORTACIÓN A CSV
# ============================================================

@login_required
def btc_export_csv(request):
    """
    Exporta transacciones BTC a CSV con filtros opcionales.
    """
    # Obtener filtros
    transaction_type = request.GET.get('transaction_type', 'ALL')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # Obtener transacciones filtradas
    transactions = get_filtered_transactions(
        user=request.user,
        transaction_type=transaction_type,
        date_from=date_from,
        date_to=date_to
    )
    
    # Convertir QuerySet a lista para evitar problemas de ORM
    transactions_list = list(transactions)
    
    # Crear respuesta CSV
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="btc_transactions.csv"'
    
    # BOM para UTF-8 (Excel lo reconozca bien)
    response.write('\ufeff')
    
    writer = csv.writer(response)
    
    # Encabezado
    writer.writerow(['Tipo', 'USD', 'BTC', 'Comisión USD', 'Precio BTC', 'Fecha'])
    
    # Datos
    for tx in transactions_list:
        writer.writerow([
            tx.get_transaction_type_display(),
            f"{tx.usd_amount:.2f}",
            f"{tx.btc_amount:.8f}",
            f"{tx.commission_usd:.2f}",
            f"{tx.btc_price_at_transaction:.2f}",
            tx.date.strftime('%Y-%m-%d'),
        ])
    
    # Métricas si se solicita
    if request.GET.get('include_metrics') == 'on':
        writer.writerow([])
        writer.writerow(['MÉTRICAS DEL PORTAFOLIO'])
        
        analysis = analyze_btc_transactions(request.user, transactions_list)
        writer.writerow(['Total USD Invertido', f"{analysis['total_usd_invested']:.2f}"])
        writer.writerow(['BTC Total Comprado', f"{analysis['total_btc_bought']:.8f}"])
        writer.writerow(['BTC Total Vendido', f"{analysis['total_btc_sold']:.8f}"])
        writer.writerow(['BTC Disponible', f"{analysis['btc_remaining']:.8f}"])
        writer.writerow(['Precio Promedio', f"{analysis['avg_buy_price']:.2f}"])
        writer.writerow(['Ganancias Realizadas', f"{analysis['realized_profit']:.2f}"])
    
    log_user_action(
        user=request.user,
        action="EXPORT",
        obj_type="BitcoinTransaction",
        obj_id=None,
        description=f"Exportación CSV de {len(transactions_list)} transacciones"
    )
    
    return response


# ============================================================
# 6. EXPORTACIÓN A PDF
# ============================================================

@login_required
def btc_export_pdf(request):
    """
    Exporta transacciones BTC a PDF con análisis detallado y gráfico.
    """
    # Obtener filtros
    transaction_type = request.GET.get('transaction_type', 'ALL')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # Obtener transacciones filtradas
    transactions = get_filtered_transactions(
        user=request.user,
        transaction_type=transaction_type,
        date_from=date_from,
        date_to=date_to
    )
    
    # Convertir QuerySet a lista para evitar problemas de ORM
    transactions = list(transactions)
    
    # Obtener precio actual
    latest_price = BitcoinMarketPrice.objects.order_by('-fetched_at').first()
    current_price = latest_price.price_usd if latest_price else Decimal('0')
    
    # Análisis (pasar lista, no QuerySet)
    analysis = analyze_btc_transactions(request.user, transactions)
    analysis_text, status, total_profit, roi = generate_portfolio_analysis(
        request.user, analysis, current_price
    )
    
    # Obtener fecha de inicio de inversiones
    first_transaction = BitcoinTransaction.objects.filter(user=request.user).order_by('date').first()
    investment_start_date = first_transaction.date.strftime('%d de %B de %Y') if first_transaction else 'N/A'
    
    # Contexto para template
    context = {
        'user': request.user,
        'transactions': transactions,
        'analysis': analysis,
        'analysis_text': analysis_text,
        'status': status,
        'total_profit': total_profit,
        'roi': roi,
        'current_price': current_price,
        'report_date': datetime.now().strftime('%d de %B de %Y'),
        'investment_start_date': investment_start_date,
        'include_metrics': request.GET.get('include_metrics') == 'on',
    }
    
    # Renderizar HTML
    html_string = render(request, 'investments/btc_report_pdf.html', context).content
    
    # Convertir a PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="btc_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf"'
    
    try:
        # Intentar usar xhtml2pdf
        from xhtml2pdf import pisa
        from io import BytesIO
        
        result = pisa.pisaDocument(BytesIO(html_string), response)
        
        if not result.err:
            log_user_action(
                user=request.user,
                action="EXPORT",
                obj_type="BitcoinTransaction",
                obj_id=None,
                description=f"Exportación PDF de {len(transactions)} transacciones"
            )
            return response
        
    except (ImportError, Exception):
        # Fallback: renderizar como HTML descargable
        response = HttpResponse(html_string, content_type='text/html; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="btc_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.html"'
        
        log_user_action(
            user=request.user,
            action="EXPORT",
            obj_type="BitcoinTransaction",
            obj_id=None,
            description=f"Exportación HTML de {len(transactions)} transacciones (PDF no disponible)"
        )
        return response


# ============================================================
# 7. OPCIONES DE EXPORTACIÓN (FORMULARIO)
# ============================================================

@login_required
def btc_export_options(request):
    """
    Muestra formulario con opciones de filtrado y exportación.
    """
    context = {
        'transaction_types': [
            ('ALL', 'Todas'),
            ('BUY', 'Solo Compras'),
            ('SELL', 'Solo Ventas'),
        ]
    }
    return render(request, 'investments/btc_export.html', context)
