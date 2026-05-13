from django.db import models
from django.conf import settings
from decimal import Decimal


class Budget(models.Model):
    """
    Presupuesto mensual por categoría de gasto.
    Un usuario puede tener un presupuesto por (categoría, mes, año).
    """
    user     = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="budgets")
    category = models.CharField(max_length=100)
    amount   = models.DecimalField(max_digits=14, decimal_places=2)
    month    = models.PositiveSmallIntegerField()   # 1–12
    year     = models.PositiveSmallIntegerField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "category", "month", "year")
        ordering = ["category"]

    def __str__(self):
        return f"{self.user} | {self.category} | {self.month}/{self.year} — ${self.amount}"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.amount <= Decimal("0"):
            raise ValidationError("El presupuesto debe ser mayor a cero.")
        if not (1 <= self.month <= 12):
            raise ValidationError("El mes debe estar entre 1 y 12.")
