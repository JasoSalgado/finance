# apps/dashboard/views.py
"""
Vistas del Dashboard

Esta vista es ahora extremadamente simple:
- Obtiene el contexto completo desde dashboard/services.py
- Maneja errores globales
- Implementa caché para mejorar rendimiento
- Renderiza el template

Toda la lógica de negocio está centralizada en services.py
"""

import logging
import csv
from datetime import datetime
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.core.cache import cache
from django.http import HttpResponse

from core.utils import add_error_message
from .services import get_dashboard_context

logger = logging.getLogger(__name__)


@login_required
def overview(request):
    """
    Vista principal del Dashboard.

    Responsabilidades:
    - Obtener el contexto desde services.py
    - Manejar errores globales
    - Cachear el resultado por 5 minutos
    - Renderizar el template

    NO contiene lógica de negocio.
    """
    user = request.user
    cache_key = f"dashboard_context_{user.id}"

    try:
        # Intentar obtener del caché
        context = cache.get(cache_key)

        if context is None:
            # Construir contexto completo desde servicios
            context = get_dashboard_context(user)

            # Guardar en caché por 5 minutos
            cache.set(cache_key, context, 300)

        # Las alertas IA se cargan de forma asíncrona desde el frontend
        # para no bloquear el render del dashboard

        return render(request, "dashboard/overview.html", context)

    except Exception as e:
        logger.critical(
            f"Error crítico en dashboard overview para usuario {user.id}: {e}",
            exc_info=True
        )
        add_error_message(
            request,
            "Error al cargar el dashboard. Por favor intenta de nuevo."
        )

        # Renderizar un dashboard vacío pero seguro
        return render(request, "dashboard/overview.html", {
            "total_income": 0,
            "total_expenses": 0,
            "balance": 0,
            "btc_metrics": {},
            "goals": [],
            "income_monthly": [],
            "expense_monthly": [],
            "expenses_by_category": [],
            "error": True,
        })


@login_required
def dashboard_export_pdf(request):
    """
    Exporta el resumen del dashboard a PDF con diseño elegante.
    """
    user = request.user
    
    try:
        # Obtener contexto del dashboard
        context = get_dashboard_context(user)
        context['report_date'] = datetime.now().strftime('%d de %B de %Y')
        context['user'] = user
        
        # Renderizar HTML
        html_string = render(request, 'dashboard/dashboard_report_pdf.html', context).content
        
        # Convertir a PDF
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="dashboard_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf"'
        
        try:
            from xhtml2pdf import pisa
            from io import BytesIO
            
            result = pisa.pisaDocument(BytesIO(html_string), response)
            if result.err:
                return HttpResponse('Error generando PDF', status=400)
        except ImportError:
            return HttpResponse('xhtml2pdf no está instalado', status=400)
        
        return response
        
    except Exception as e:
        logger.error(f"Error exportando PDF del dashboard: {e}", exc_info=True)
        return HttpResponse('Error al generar el reporte', status=400)


@login_required
def dashboard_export_csv(request):
    """
    Exporta el resumen del dashboard a CSV.
    """
    user = request.user
    
    try:
        # Obtener contexto del dashboard
        context = get_dashboard_context(user)
        
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="dashboard_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        
        # BOM para UTF-8
        response.write('\ufeff')
        
        writer = csv.writer(response)
        
        # Encabezados
        writer.writerow(['RESUMEN DEL DASHBOARD'])
        writer.writerow(['Generado:', datetime.now().strftime('%d de %B de %Y')])
        writer.writerow([])
        
        # Sección: Ingresos, Gastos, Balance
        writer.writerow(['FINANZAS GENERALES'])
        writer.writerow(['Total Ingresos', f"${context.get('total_income', 0):.2f}"])
        writer.writerow(['Total Gastos', f"${context.get('total_expenses', 0):.2f}"])
        writer.writerow(['Balance', f"${context.get('balance', 0):.2f}"])
        writer.writerow([])
        
        # Sección: Bitcoin
        writer.writerow(['PORTAFOLIO BTC'])
        btc_metrics = context.get('btc_metrics', {})
        writer.writerow(['BTC Total', f"{btc_metrics.get('btc_total', 0)}"])
        writer.writerow(['USD Invertido', f"${btc_metrics.get('total_usd_invertido', 0):.2f}"])
        writer.writerow(['Valor Actual', f"${btc_metrics.get('valor_actual', 0):.2f}"])
        writer.writerow(['ROI %', f"{btc_metrics.get('roi', 'N/A')}"])
        writer.writerow([])
        
        # Sección: Metas
        if context.get('goals'):
            writer.writerow(['METAS'])
            writer.writerow(['Título', 'Progreso', 'Aportaciones', 'Meta', 'Estado'])
            for goal in context['goals']:
                writer.writerow([
                    goal.title,
                    f"{goal.progress}%",
                    f"${goal.current_amount}",
                    f"${goal.target_amount}",
                    'Completada' if goal.is_completed else 'En Progreso'
                ])
        
        return response
        
    except Exception as e:
        logger.error(f"Error exportando CSV del dashboard: {e}", exc_info=True)
        return HttpResponse('Error al generar el reporte', status=400)
