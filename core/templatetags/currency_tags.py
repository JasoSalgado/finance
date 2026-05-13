# core/templatetags/currency_tags.py
"""
Template tags para mostrar montos en la moneda preferida del usuario.

Uso en templates:
    {% load currency_tags %}
    {{ total_income|to_currency:request.user }}
    {{ balance|to_currency:request.user }}
"""
from decimal import Decimal
from django import template
from core.currency import convert_to_user_currency, format_amount, CURRENCY_SYMBOLS

register = template.Library()


@register.filter
def to_currency(amount, user):
    """
    Convierte un monto (almacenado en USD) a la moneda del usuario y lo formatea.
    Uso: {{ amount|to_currency:request.user }}
    """
    if amount is None:
        return "—"
    try:
        amount_dec   = Decimal(str(amount))
        currency     = getattr(user, "currency", "USD")
        converted    = convert_to_user_currency(amount_dec, currency)
        return format_amount(converted, currency)
    except Exception:
        return str(amount)


@register.filter
def currency_symbol(user):
    """Retorna el símbolo de la moneda del usuario. Uso: {{ request.user|currency_symbol }}"""
    currency = getattr(user, "currency", "USD")
    return CURRENCY_SYMBOLS.get(currency, "$")


@register.filter
def currency_code(user):
    """Retorna el código ISO de la moneda del usuario."""
    return getattr(user, "currency", "USD")
