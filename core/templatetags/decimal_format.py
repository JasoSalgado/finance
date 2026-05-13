from django import template
from decimal import Decimal
import locale

register = template.Library()


@register.filter
def currency_format(value, decimals=2):
    """
    Formatea un número con separadores de miles en estilo US y decimales.
    
    Uso en template: {{ valor|currency_format }} o {{ valor|currency_format:0 }}
    
    Ejemplos:
    - 1000.00 → 1,000.00
    - 1000 → 1,000.00
    - 1000 con 0 decimales → 1,000
    - 1234567.89 con 2 decimales → 1,234,567.89
    """
    if value is None:
        return "0.00"
    
    try:
        decimals = int(decimals) if isinstance(decimals, str) else decimals
    except (ValueError, TypeError):
        decimals = 2
    
    # Convertir a Decimal
    if isinstance(value, Decimal):
        d = value
    else:
        try:
            # Si es string, limpiar y convertir
            if isinstance(value, str):
                value = value.replace(",", ".").strip()
            d = Decimal(str(value))
        except Exception:
            return "0.00"
    
    # Formatear con separadores de miles
    if decimals == 0:
        return "{:,.0f}".format(d)
    else:
        return "{:,.{decimals}f}".format(d, decimals=decimals)


@register.filter
def percentage_format(value, decimals=2):
    """
    Formatea un número como porcentaje con punto decimal (no coma).
    
    Uso en template: {{ valor|percentage_format }} o {{ valor|percentage_format:0 }}
    
    Ejemplos:
    - 98.91 → 98.91%
    - 98.909 con 2 decimales → 98.91%
    - 50 con 0 decimales → 50%
    """
    if value is None:
        return "0.00%"
    
    try:
        decimals = int(decimals) if isinstance(decimals, str) else decimals
    except (ValueError, TypeError):
        decimals = 2
    
    # Convertir a float o Decimal
    if isinstance(value, (int, float, Decimal)):
        num = float(value)
    else:
        try:
            # Si es string, limpiar y convertir
            if isinstance(value, str):
                value = value.replace(",", ".").strip().rstrip("%")
            num = float(value)
        except Exception:
            return "0.00%"
    
    # Formatear con el número de decimales especificado
    if decimals == 0:
        return f"{num:.0f}%"
    else:
        return f"{num:.{decimals}f}%"


@register.filter
def decimal_us(value):
    """
    Convierte un número localizado (con coma) a formato US (con punto).
    
    Uso en template: {{ valor|decimal_us }}
    
    Ejemplos:
    - 121,00 → 121.00
    - 0,01894300 → 0.01894300
    - Decimal('121.00') → 121.00
    """
    if value is None:
        return ""
    
    # Si es Decimal, convertir a string
    if isinstance(value, Decimal):
        value = str(value)
    else:
        value = str(value)
    
    # Reemplazar coma por punto
    return value.replace(",", ".")


@register.filter
def decimal_us_format(value, decimals=2):
    """
    Convierte a formato US y aplica formato de decimales.
    
    Uso en template: {{ valor|decimal_us_format:8 }}
    
    Ejemplos:
    - 121,00 con 2 decimales → 121.00
    - 0,01894300 con 8 decimales → 0.01894300
    """
    if value is None:
        return ""
    
    try:
        decimals = int(decimals) if isinstance(decimals, str) else decimals
    except (ValueError, TypeError):
        decimals = 2
    
    # Convertir a Decimal
    if isinstance(value, Decimal):
        d = value
    else:
        try:
            # Reemplazar coma por punto si es string
            if isinstance(value, str):
                value = value.replace(",", ".")
            d = Decimal(str(value))
        except Exception:
            return ""
    
    # Formatear con cantidad específica de decimales
    format_str = f"{{:.{decimals}f}}"
    return format_str.format(d)
