from django import forms
from django.utils import timezone
from .models import Budget

MONTH_CHOICES = [
    (1, "Enero"), (2, "Febrero"), (3, "Marzo"), (4, "Abril"),
    (5, "Mayo"),  (6, "Junio"),   (7, "Julio"), (8, "Agosto"),
    (9, "Septiembre"), (10, "Octubre"), (11, "Noviembre"), (12, "Diciembre"),
]


class BudgetForm(forms.ModelForm):
    month = forms.ChoiceField(choices=MONTH_CHOICES, label="Mes")
    year  = forms.IntegerField(
        min_value=2000, max_value=2100, label="Año",
        initial=lambda: timezone.now().year,
    )

    class Meta:
        model  = Budget
        fields = ["category", "amount", "month", "year"]
        labels = {
            "category": "Categoría",
            "amount":   "Monto límite (USD)",
        }
        widgets = {
            "category": forms.TextInput(attrs={"placeholder": "ej. Comida, Transporte…"}),
            "amount":   forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
        }

    def clean_month(self):
        return int(self.cleaned_data["month"])
