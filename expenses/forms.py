# apps/expenses/forms.py
"""
Formularios para la gestión de gastos.

Incluye:
- Widget de fecha con selector moderno.
- Campos estilizados con clases Bootstrap.
"""

from django import forms
from django.utils.timezone import now
from .models import Expense


class ExpenseForm(forms.ModelForm):
    date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        initial=now().date(),
    )

    class Meta:
        model = Expense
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
