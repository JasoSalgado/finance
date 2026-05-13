from django.db import models
from django.conf import settings
from decimal import Decimal

class BitcoinTransaction(models.Model):
    BUY = "BUY"
    SELL = "SELL"
    TYPE_CHOICES = ((BUY, "Compra"), (SELL, "Venta"))

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    transaction_type = models.CharField(max_length=4, choices=TYPE_CHOICES, db_index=True)
    usd_amount = models.DecimalField(max_digits=14, decimal_places=2)
    btc_amount = models.DecimalField(max_digits=18, decimal_places=8)
    commission_usd = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    btc_price_at_transaction = models.DecimalField(max_digits=14, decimal_places=2)
    date = models.DateField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        from django.core.exceptions import ValidationError
        
        # Chequear que los valores no sean None
        if self.usd_amount is None or self.btc_amount is None:
            raise ValidationError("Los montos en USD y BTC son requeridos.")
        
        if self.usd_amount <= Decimal("0") or self.btc_amount <= Decimal("0"):
            raise ValidationError("Montos deben ser positivos.")
        
        if self.commission_usd is None:
            self.commission_usd = Decimal("0.00")
        
        if self.commission_usd < Decimal("0"):
            raise ValidationError("La comisión no puede ser negativa.")

    def __str__(self):
        return f"{self.user} - {self.transaction_type} {self.btc_amount} BTC"


class BitcoinMarketPrice(models.Model):
    price_usd = models.DecimalField(max_digits=14, decimal_places=2)
    fetched_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.price_usd} USD @ {self.fetched_at}"
