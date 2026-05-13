from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from users.models import User
from investments.models import BitcoinTransaction
from investments.services import get_average_price, get_user_btc_totals

class BitcoinModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="u1", password="pass")

    def test_btc_totals_and_average_price(self):
        BitcoinTransaction.objects.create(
            user=self.user,
            transaction_type=BitcoinTransaction.BUY,
            usd_amount=Decimal("1000.00"),
            btc_amount=Decimal("0.05000000"),
            commission_usd=Decimal("10.00"),
            btc_price_at_transaction=Decimal("20000.00"),
            date=timezone.now().date(),
        )
        BitcoinTransaction.objects.create(
            user=self.user,
            transaction_type=BitcoinTransaction.BUY,
            usd_amount=Decimal("500.00"),
            btc_amount=Decimal("0.02000000"),
            commission_usd=Decimal("5.00"),
            btc_price_at_transaction=Decimal("25000.00"),
            date=timezone.now().date(),
        )
        btc_total, _, _ = get_user_btc_totals(self.user)
        self.assertEqual(btc_total, Decimal("0.07000000"))
        avg = get_average_price(self.user)
        total_usd = Decimal("1000.00") + Decimal("10.00") + Decimal("500.00") + Decimal("5.00")
        expected_avg = (total_usd / Decimal("0.07000000")).quantize(Decimal("0.01"))
        self.assertEqual(avg, expected_avg)
