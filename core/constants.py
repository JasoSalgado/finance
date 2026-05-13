# apps/core/constants.py
"""
Constantes globales del proyecto
Centraliza valores mágicos y configuraciones
"""

# Límites financieros
MAX_TRANSACTION_AMOUNT = 1_000_000_000  # $1 billón - límite superior razonable
MIN_TRANSACTION_AMOUNT = 0.01  # 1 centavo mínimo
MAX_GOAL_AMOUNT = 100_000_000  # $100 millones
MIN_GOAL_AMOUNT = 1.00  # $1 mínimo

# Paginación
ITEMS_PER_PAGE = 25
MAX_ITEMS_PER_PAGE = 100

# Mensajes de error
ERROR_MESSAGES = {
    'invalid_amount': 'El monto debe estar entre ${min} y ${max}',
    'negative_amount': 'El monto no puede ser negativo',
    'zero_amount': 'El monto debe ser mayor a cero',
    'invalid_date': 'La fecha ingresada no es válida',
    'future_date': 'La fecha no puede ser futura',
    'past_date': 'La fecha no puede ser pasada',
    'permission_denied': 'No tienes permisos para realizar esta acción',
    'object_not_found': 'El elemento solicitado no existe',
    'generic_error': 'Ha ocurrido un error. Por favor intenta de nuevo.',
    'insufficient_funds': 'Fondos insuficientes para realizar esta operación',
}

# Mensajes de éxito
SUCCESS_MESSAGES = {
    'created': '{object} creado exitosamente',
    'updated': '{object} actualizado exitosamente',
    'deleted': '{object} eliminado exitosamente',
    'action_completed': 'Acción completada exitosamente',
}

# Logs
LOG_ACTIONS = {
    'CREATE': 'Creación',
    'UPDATE': 'Actualización',
    'DELETE': 'Eliminación',
    'VIEW': 'Visualización',
    'EXPORT': 'Exportación',
}