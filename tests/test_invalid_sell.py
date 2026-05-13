from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from django.core.exceptions import ValidationError
from users.models import User
from investments.models import BitcoinTransaction
from investments.services import create_btc_transaction

class InvalidSellTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="u1", password="pass")
        BitcoinTransaction.objects.create(
            user=self.user,
            transaction_type=BitcoinTransaction.BUY,
            usd_amount=Decimal("1000.00"),
            btc_amount=Decimal("0.05000000"),
            commission_usd=Decimal("0.00"),
            btc_price_at_transaction=Decimal("20000.00"),
            date=timezone.now().date(),
        )

    def test_cannot_sell_more_than_owned(self):
        with self.assertRaises(ValidationError):
            create_btc_transaction(
                user=self.user,
                transaction_type=BitcoinTransaction.SELL,
                usd_amount=Decimal("500.00"),
                btc_amount=Decimal("0.10000000"),
                commission_usd=Decimal("0.00"),
                btc_price=Decimal("25000.00"),
                date=timezone.now().date(),
            )
