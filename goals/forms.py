# apps/goals/forms.py
"""
Formularios profesionales para la gestión de metas y contribuciones.

Este archivo centraliza TODAS las validaciones:
- Monto objetivo dentro de límites
- Fecha objetivo válida
- Título no vacío
- Contribuciones positivas
- No exceder objetivo (con advertencia opcional)
- Fechas coherentes
"""

from django import forms
from django.utils.timezone import now
from decimal import Decimal
from datetime import date

from .models import Goal, GoalContribution
from core.constants import MIN_GOAL_AMOUNT, MAX_GOAL_AMOUNT


# ============================================================
# FORMULARIO DE META
# ============================================================

class GoalForm(forms.ModelForm):
    target_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        required=True,
        label="Fecha objetivo"
    )

    class Meta:
        model = Goal
        fields = ["title", "target_amount", "target_date"]
        labels = {
            "title":         "Título",
            "target_amount": "Monto objetivo (USD)",
        }
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "ej. Fondo de emergencia, Vacaciones…"}),
            "target_amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0.01"}),
        }

    # ------------------------------
    # Validaciones por campo
    # ------------------------------

    def clean_title(self):
        title = self.cleaned_data.get("title", "").strip()

        if not title:
            raise forms.ValidationError("El título no puede estar vacío.")

        return title

    def clean_target_amount(self):
        amount = self.cleaned_data.get("target_amount")

        if amount is None or amount <= 0:
            raise forms.ValidationError("El monto objetivo debe ser positivo.")

        if amount < Decimal(str(MIN_GOAL_AMOUNT)):
            raise forms.ValidationError(
                f"El monto objetivo mínimo es ${MIN_GOAL_AMOUNT}."
            )

        if amount > Decimal(str(MAX_GOAL_AMOUNT)):
            raise forms.ValidationError(
                f"El monto objetivo máximo permitido es ${MAX_GOAL_AMOUNT}."
            )

        return amount

    def clean_target_date(self):
        target_date = self.cleaned_data.get("target_date")

        if target_date is None:
            raise forms.ValidationError("Debes seleccionar una fecha objetivo.")

        if target_date <= date.today():
            raise forms.ValidationError(
                "La fecha objetivo debe ser al menos 1 día en el futuro."
            )

        return target_date

    # ------------------------------
    # Validaciones cruzadas
    # ------------------------------

    def clean(self):
        cleaned = super().clean()

        amount = cleaned.get("target_amount")
        target_date = cleaned.get("target_date")

        # Si estamos editando, validar que el objetivo no sea menor al monto actual
        if self.instance and self.instance.pk:
            current = self.instance.current_amount

            if amount and amount < current:
                self.add_error(
                    "target_amount",
                    f"El monto objetivo (${amount}) no puede ser menor "
                    f"al monto ya ahorrado (${current})."
                )

        return cleaned


# ============================================================
# FORMULARIO DE CONTRIBUCIÓN
# ============================================================

class GoalContributionForm(forms.ModelForm):
    date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        initial=now().date(),
        label="Fecha de contribución"
    )

    class Meta:
        model = GoalContribution
        fields = ["amount", "date"]
        labels = {
            "amount": "Monto a aportar (USD)",
        }
        widgets = {
            "amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0.01"}),
        }

    # ------------------------------
    # Validaciones por campo
    # ------------------------------

    def clean_amount(self):
        amount = self.cleaned_data.get("amount")

        if amount is None or amount <= 0:
            raise forms.ValidationError("El monto debe ser positivo.")

        return amount

    def clean_date(self):
        d = self.cleaned_data.get("date")

        if d is None:
            raise forms.ValidationError("Debes seleccionar una fecha.")

        if d > date.today():
            raise forms.ValidationError("No puedes registrar contribuciones futuras.")

        return d

    # ------------------------------
    # Validaciones cruzadas
    # ------------------------------

    def clean(self):
        cleaned = super().clean()

        amount = cleaned.get("amount")
        goal = self.initial.get("goal_instance")  # Lo pasaremos desde la vista

        if goal and amount:
            new_total = goal.current_amount + amount

            if new_total > goal.target_amount:
                # No bloqueamos; guardamos una advertencia que la vista puede mostrar
                self.cleaned_data["_exceeds_warning"] = (
                    (
                        f"Esta contribución excede el objetivo por "
                        f"${new_total - goal.target_amount:.2f}. "
                        "Puedes continuar si lo deseas."
                    )
                )

        return cleaned
