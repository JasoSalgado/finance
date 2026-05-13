from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from users.models import User
from investments.models import BitcoinTransaction, BitcoinMarketPrice
from investments.services import get_portfolio_metrics

class RoiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="u1", password="pass")

    def test_roi_calculation(self):
        BitcoinTransaction.objects.create(
            user=self.user,
            transaction_type=BitcoinTransaction.BUY,
            usd_amount=Decimal("1000.00"),
            btc_amount=Decimal("0.05000000"),
            commission_usd=Decimal("0.00"),
            btc_price_at_transaction=Decimal("20000.00"),
            date=timezone.now().date(),
        )
        BitcoinMarketPrice.objects.create(price_usd=Decimal("30000.00"))
        metrics = get_portfolio_metrics(self.user)
        valor_actual = metrics["valor_actual"]
        total_invertido = metrics["total_usd_invertido"]
        roi = metrics["roi"]
        expected_valor = (Decimal("0.05000000") * Decimal("30000.00")).quantize(Decimal("0.01"))
        self.assertEqual(valor_actual, expected_valor)
        expected_roi = ((expected_valor - total_invertido) / total_invertido * Decimal("100")).quantize(
            Decimal("0.01")
        )
        self.assertEqual(roi, expected_roi)
