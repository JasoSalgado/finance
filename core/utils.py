# apps/core/utils.py
"""
Utilidades y helpers para el proyecto
Funciones reutilizables para validaciones y operaciones comunes
"""
import logging
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Tuple, Optional
from django.contrib import messages
from django.db import transaction

from .constants import (
    MAX_TRANSACTION_AMOUNT,
    MIN_TRANSACTION_AMOUNT,
    ERROR_MESSAGES,
)

logger = logging.getLogger(__name__)


def validate_amount(
    amount: any,
    min_amount: Decimal = Decimal(str(MIN_TRANSACTION_AMOUNT)),
    max_amount: Decimal = Decimal(str(MAX_TRANSACTION_AMOUNT)),
    field_name: str = "monto"
) -> Tuple[bool, Optional[str]]:
    """
    Valida que un monto sea válido y esté dentro de los límites
    
    Args:
        amount: Monto a validar
        min_amount: Monto mínimo permitido
        max_amount: Monto máximo permitido
        field_name: Nombre del campo para mensajes de error
    
    Returns:
        Tuple (es_valido, mensaje_error)
    """
    try:
        # Convertir a Decimal
        if isinstance(amount, str):
            amount = Decimal(amount)
        elif isinstance(amount, (int, float)):
            amount = Decimal(str(amount))
        elif not isinstance(amount, Decimal):
            return False, f"El {field_name} debe ser un número válido"
        
        # Validar que sea positivo
        if amount <= 0:
            return False, f"El {field_name} debe ser mayor a cero"
        
        # Validar límites
        if amount < min_amount or amount > max_amount:
            return False, ERROR_MESSAGES['invalid_amount'].format(
                min=min_amount,
                max=max_amount
            )
        
        return True, None
        
    except (ValueError, InvalidOperation, TypeError) as e:
        logger.warning(f"Error validando monto: {e}")
        return False, f"El {field_name} no es válido"


def validate_date(
    date_value: any,
    allow_future: bool = False,
    allow_past: bool = True,
    field_name: str = "fecha"
) -> Tuple[bool, Optional[str]]:
    """
    Valida que una fecha sea válida
    
    Args:
        date_value: Fecha a validar
        allow_future: Si se permiten fechas futuras
        allow_past: Si se permiten fechas pasadas
        field_name: Nombre del campo para mensajes
    
    Returns:
        Tuple (es_valido, mensaje_error)
    """
    try:
        # Convertir a date si es datetime
        if isinstance(date_value, datetime):
            date_value = date_value.date()
        
        # Validar tipo
        if not isinstance(date_value, date):
            return False, f"La {field_name} no es válida"
        
        today = date.today()
        
        # Validar fecha futura
        if not allow_future and date_value > today:
            return False, ERROR_MESSAGES['future_date']
        
        # Validar fecha pasada
        if not allow_past and date_value < today:
            return False, ERROR_MESSAGES['past_date']
        
        return True, None
        
    except (ValueError, TypeError) as e:
        logger.warning(f"Error validando fecha: {e}")
        return False, ERROR_MESSAGES['invalid_date']


def safe_decimal_division(
    numerator: any,
    denominator: any,
    default: Decimal = Decimal('0.00')
) -> Decimal:
    """
    Realiza una división segura retornando un valor por defecto en caso de error
    
    Args:
        numerator: Numerador
        denominator: Denominador
        default: Valor por defecto si hay error
    
    Returns:
        Resultado de la división o valor por defecto
    """
    try:
        num = Decimal(str(numerator))
        den = Decimal(str(denominator))
        
        if den == 0:
            return default
        
        return num / den
        
    except (ValueError, InvalidOperation, TypeError, ZeroDivisionError):
        return default


def calculate_progress_percentage(
    current: any,
    target: any,
    max_percentage: float = 100.0
) -> float:
    """
    Calcula el porcentaje de progreso de forma segura
    
    Args:
        current: Valor actual
        target: Valor objetivo
        max_percentage: Porcentaje máximo a retornar
    
    Returns:
        Porcentaje de progreso (0.0 - max_percentage)
    """
    try:
        current_val = float(current) if current else 0.0
        target_val = float(target) if target else 0.0
        
        if target_val <= 0:
            return 0.0
        
        percentage = (current_val / target_val) * 100.0
        return min(percentage, max_percentage)
        
    except (ValueError, TypeError, ZeroDivisionError):
        return 0.0


def log_user_action(user, action: str, obj_type: str, obj_id: int, description: str = ""):
    """
    Registra una acción de usuario en el log del sistema
    
    Args:
        user: Usuario que realiza la acción
        action: Tipo de acción (CREATE, UPDATE, DELETE, etc.)
        obj_type: Tipo de objeto (Goal, Transaction, etc.)
        obj_id: ID del objeto
        description: Descripción adicional
    """
    from core.models import SystemLog
    
    try:
        SystemLog.objects.create(
            user=user,
            level='INFO',
            action=f"{action} - {obj_type}",
            description=f"{obj_type} ID: {obj_id}. {description}",
        )
    except Exception as e:
        logger.error(f"Error registrando log de usuario: {e}")


def add_success_message(request, object_type: str, action: str = 'created'):
    """
    Agrega un mensaje de éxito estandarizado
    
    Args:
        request: Request de Django
        object_type: Tipo de objeto (ej: 'Meta', 'Gasto')
        action: Acción realizada
    """
    action_text = {
        'created': 'creado',
        'updated': 'actualizado',
        'deleted': 'eliminado',
    }.get(action, 'procesado')
    
    messages.success(
        request,
        f"{object_type} {action_text} exitosamente."
    )


def add_error_message(request, error_msg: str = None):
    """
    Agrega un mensaje de error estandarizado
    
    Args:
        request: Request de Django
        error_msg: Mensaje personalizado (opcional)
    """
    messages.error(
        request,
        error_msg or ERROR_MESSAGES['generic_error']
    )


class ValidationError(Exception):
    """Excepción personalizada para errores de validación"""
    pass

def invalidate_dashboard_cache(user):
    """
    Invalida el cache del dashboard y las alertas IA para un usuario específico.
    Debe llamarse cada vez que se creen, editen o eliminen datos financieros.
    """
    from django.core.cache import cache
    cache.delete(f"dashboard_context_{user.id}")
    cache.delete(f"ai_alerts_{user.id}")


def apply_standard_filters(queryset, request, search_fields=("description", "category")):
    """
    Aplica los filtros estándar (month, year, category, q) a cualquier queryset
    que tenga los campos date, category y los campos de búsqueda indicados.
    Reutilizable en income, expenses y cualquier app similar.
    """
    from django.db.models import Q

    month    = request.GET.get("month", "").strip()
    year     = request.GET.get("year", "").strip()
    category = request.GET.get("category", "").strip()
    q        = request.GET.get("q", "").strip()

    if month:
        queryset = queryset.filter(date__month=month)
    if year:
        queryset = queryset.filter(date__year=year)
    if category:
        queryset = queryset.filter(category=category)
    if q:
        q_filter = Q()
        for field in search_fields:
            q_filter |= Q(**{f"{field}__icontains": q})
        queryset = queryset.filter(q_filter)

    return queryset
