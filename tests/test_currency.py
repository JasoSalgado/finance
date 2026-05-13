"""
Tests para core/currency.py
Cubre: conversión USD↔moneda, formato, manejo de cache, edge cases.
"""
from decimal import Decimal
from unittest.mock import patch, MagicMock
from django.test import TestCase
from django.core.cache import cache

from core.currency import (
    get_rate, convert, format_amount,
    convert_to_user_currency, convert_from_user_currency,
    CURRENCY_SYMBOLS,
)


MOCK_RATES = {
    "USD": 1.0, "MXN": 17.5, "EUR": 0.92,
    "GBP": 0.79, "BRL": 4.97,
}


class CurrencyConversionTest(TestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def _patch_rates(self):
        return patch("core.currency.get_rates", return_value=MOCK_RATES)

    def test_same_currency_returns_one(self):
        rate = get_rate("USD", "USD")
        self.assertEqual(rate, Decimal("1"))

    def test_usd_to_mxn_rate(self):
        with self._patch_rates():
            rate = get_rate("USD", "MXN")
        self.assertAlmostEqual(float(rate), 17.5, places=2)

    def test_convert_usd_to_mxn(self):
        with self._patch_rates():
            result = convert(Decimal("100"), "USD", "MXN")
        self.assertEqual(result, Decimal("1750.00"))

    def test_convert_mxn_to_usd(self):
        with self._patch_rates():
            result = convert(Decimal("175"), "MXN", "USD")
        self.assertAlmostEqual(float(result), 10.0, places=1)

    def test_convert_same_currency(self):
        result = convert(Decimal("500"), "USD", "USD")
        self.assertEqual(result, Decimal("500"))

    def test_convert_to_user_currency(self):
        with self._patch_rates():
            result = convert_to_user_currency(Decimal("50"), "MXN")
        self.assertEqual(result, Decimal("875.00"))

    def test_convert_from_user_currency(self):
        with self._patch_rates():
            result = convert_from_user_currency(Decimal("1750"), "MXN")
        self.assertAlmostEqual(float(result), 100.0, places=1)

    def test_fallback_when_api_fails(self):
        with patch("core.currency.get_rates", return_value={}):
            result = convert(Decimal("100"), "USD", "MXN")
        self.assertEqual(result, Decimal("100"))  # Retorna sin conversión


class FormatAmountTest(TestCase):
    def test_usd_format(self):
        result = format_amount(Decimal("1500.50"), "USD")
        self.assertIn("1,500.50", result)
        self.assertIn("USD", result)

    def test_mxn_format(self):
        result = format_amount(Decimal("17500"), "MXN")
        self.assertIn("MXN", result)

    def test_eur_symbol(self):
        result = format_amount(Decimal("100"), "EUR")
        self.assertIn("€", result)

    def test_gbp_symbol(self):
        result = format_amount(Decimal("100"), "GBP")
        self.assertIn("£", result)

    def test_all_currencies_have_symbol(self):
        for code in ("USD", "MXN", "EUR", "GBP", "CAD", "ARS", "COP", "CLP", "PEN", "BRL"):
            self.assertIn(code, CURRENCY_SYMBOLS)
