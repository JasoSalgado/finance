from django import forms
from django.utils.timezone import now
from .models import RecurringTransaction


class RecurringTransactionForm(forms.ModelForm):
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        initial=now().date,
    )
    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}),
    )

    class Meta:
        model  = RecurringTransaction
        fields = ["name", "type", "amount", "category", "frequency", "day_of_month", "start_date", "end_date", "is_active"]
        labels = {
            "name":         "Nombre",
            "type":         "Tipo",
            "amount":       "Monto (USD)",
            "category":     "Categoría",
            "frequency":    "Frecuencia",
            "day_of_month": "Día del mes (1-28)",
            "start_date":   "Fecha de inicio",
            "end_date":     "Fecha de fin (opcional)",
            "is_active":    "Activa",
        }
        widgets = {
            "name":         forms.TextInput(attrs={"class": "form-control"}),
            "type":         forms.Select(attrs={"class": "form-select"}),
            "amount":       forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0.01"}),
            "category":     forms.TextInput(attrs={"class": "form-control"}),
            "frequency":    forms.Select(attrs={"class": "form-select"}),
            "day_of_month": forms.NumberInput(attrs={"class": "form-control", "min": "1", "max": "28"}),
        }
