# core/currency.py
"""
Servicio de conversión de monedas.

Usa la API gratuita de Open Exchange Rates (frankfurter.app) — sin API key.
Las tasas se cachean 6 horas para no saturar la API.

Uso:
    from core.currency import convert, format_amount, get_rate
    convert(Decimal("100"), "USD", "MXN")   → Decimal("1750.00")
    format_amount(Decimal("1750"), "MXN")   → "$1,750.00 MXN"
"""

import logging
from decimal import Decimal, ROUND_HALF_UP

import requests
from django.core.cache import cache

logger = logging.getLogger(__name__)

RATES_CACHE_KEY = "currency_rates_usd_base"
RATES_CACHE_TTL = 6 * 3600   # 6 horas
RATES_API_URL   = "https://api.frankfurter.app/latest?base=USD"

CURRENCY_SYMBOLS = {
    "USD": "$",  "MXN": "$",  "EUR": "€",  "GBP": "£",
    "CAD": "$",  "ARS": "$",  "COP": "$",  "CLP": "$",
    "PEN": "S/", "BRL": "R$",
}


def _fetch_rates() -> dict:
    """Descarga tasas de cambio con base USD. Retorna dict {currency: rate}."""
    try:
        resp = requests.get(RATES_API_URL, timeout=10)
        resp.raise_for_status()
        data  = resp.json()
        rates = data.get("rates", {})
        rates["USD"] = 1.0   # base
        cache.set(RATES_CACHE_KEY, rates, RATES_CACHE_TTL)
        logger.info("Tasas de cambio actualizadas desde frankfurter.app")
        return rates
    except Exception as e:
        logger.warning("Error obteniendo tasas de cambio: %s", e)
        return {}


def get_rates() -> dict:
    """Retorna las tasas cacheadas o las descarga si no hay cache."""
    rates = cache.get(RATES_CACHE_KEY)
    if rates is None:
        rates = _fetch_rates()
    return rates or {}


def get_rate(from_currency: str, to_currency: str) -> Decimal:
    """
    Retorna la tasa de conversión de from_currency → to_currency.
    Si no se pueden obtener las tasas, retorna 1 (sin conversión).
    """
    if from_currency == to_currency:
        return Decimal("1")

    rates = get_rates()
    if not rates:
        return Decimal("1")

    try:
        # Convertir via USD como base
        rate_from = Decimal(str(rates.get(from_currency, 1)))
        rate_to   = Decimal(str(rates.get(to_currency,   1)))
        return (rate_to / rate_from).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    except Exception as e:
        logger.warning("Error calculando tasa %s→%s: %s", from_currency, to_currency, e)
        return Decimal("1")


def convert(amount: Decimal, from_currency: str, to_currency: str) -> Decimal:
    """
    Convierte un monto de from_currency a to_currency.
    Siempre retorna un Decimal válido.
    """
    if from_currency == to_currency:
        return amount
    try:
        rate = get_rate(from_currency, to_currency)
        return (amount * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except Exception:
        return amount


def format_amount(amount: Decimal, currency: str) -> str:
    """
    Formatea un monto con símbolo y código de moneda.
    Ej: format_amount(Decimal("1750.50"), "MXN") → "$1,750.50 MXN"
    """
    symbol = CURRENCY_SYMBOLS.get(currency, "")
    try:
        formatted = f"{float(amount):,.2f}"
    except Exception:
        formatted = str(amount)
    return f"{symbol}{formatted} {currency}"


def convert_from_user_currency(amount: Decimal, user_currency: str) -> Decimal:
    """Convierte monto de la moneda del usuario a USD (para almacenar)."""
    return convert(amount, user_currency, "USD")


def convert_to_user_currency(amount_usd: Decimal, user_currency: str) -> Decimal:
    """Convierte monto de USD a la moneda preferida del usuario (para mostrar)."""
    return convert(amount_usd, "USD", user_currency)
