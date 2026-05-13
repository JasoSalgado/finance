# apps/income/forms.py
"""
Formularios para la gestión de ingresos.

Incluye:
- Widget de fecha con selector moderno.
- Campos estilizados con clases Bootstrap.
"""

from django import forms
from django.utils.timezone import now
from .models import Income
from django.core.exceptions import ValidationError
from decimal import Decimal
from core.constants import MAX_TRANSACTION_AMOUNT
from core.utils import validate_amount, validate_date


class IncomeForm(forms.ModelForm):
    date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        initial=now().date(),
    )

    class Meta:
        model = Income
        fields = ["amount", "category", "description", "date"]
        labels = {
            "amount":      "Monto (USD)",
            "category":    "Categoría",
            "description": "Descripción",
            "date":        "Fecha",
        }
        widgets = {
            "amount": forms.NumberInput(attrs={"class": "form-control"}),
            "category": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.TextInput(attrs={"class": "form-control"}),
        }

    def clean_amount(self):
        amount = self.cleaned_data.get("amount")
        is_valid, error = validate_amount(
            amount=amount,
            max_amount=Decimal(str(MAX_TRANSACTION_AMOUNT)),
            field_name="monto del ingreso",
        )
        if not is_valid:
            raise ValidationError(error)
        return amount

    def clean_date(self):
        date_value = self.cleaned_data.get("date")
        is_valid, error = validate_date(
            date_value=date_value,
            allow_future=False,
            field_name="fecha del ingreso",
        )
        if not is_valid:
            raise ValidationError(error)
        return date_value
