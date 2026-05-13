from django.db import models
from django.conf import settings
from decimal import Decimal


class RecurringTransaction(models.Model):
    """
    Define una transacción que se repite periódicamente.
    Cuando se ejecuta `process_recurring`, crea los registros
    reales en Income o Expense según el tipo.
    """

    TYPE_CHOICES = [
        ("income",  "Ingreso"),
        ("expense", "Gasto"),
    ]
    FREQUENCY_CHOICES = [
        ("monthly",    "Mensual"),
        ("biweekly",   "Quincenal"),
        ("weekly",     "Semanal"),
    ]

    user        = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recurring_transactions")
    name        = models.CharField(max_length=150)
    type        = models.CharField(max_length=10, choices=TYPE_CHOICES)
    amount      = models.DecimalField(max_digits=14, decimal_places=2)
    category    = models.CharField(max_length=100)
    frequency   = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default="monthly")
    day_of_month = models.PositiveSmallIntegerField(
        default=1,
        help_text="Día del mes en que se genera (1-28). Solo aplica para frecuencia mensual/quincenal.",
    )
    start_date  = models.DateField()
    end_date    = models.DateField(null=True, blank=True, help_text="Dejar en blanco para indefinido.")
    is_active   = models.BooleanField(default=True)
    last_run    = models.DateField(null=True, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.get_type_display()} recurrente: {self.name} (${self.amount} {self.get_frequency_display()})"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.amount <= Decimal("0"):
            raise ValidationError("El monto debe ser mayor a cero.")
        if not (1 <= self.day_of_month <= 28):
            raise ValidationError("El día del mes debe estar entre 1 y 28.")
        if self.end_date and self.end_date < self.start_date:
            raise ValidationError("La fecha de fin no puede ser anterior a la de inicio.")
