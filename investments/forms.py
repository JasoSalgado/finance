# apps/investments/forms.py
"""
Formulario profesional para transacciones BTC.

Este formulario:
- Contiene TODAS las validaciones necesarias
- Limpia completamente la vista btc_create
- Garantiza datos coherentes antes de llegar al servicio
"""

from django import forms
from django.utils.timezone import now
from decimal import Decimal
from .models import BitcoinTransaction
from .services import get_user_btc_totals


class BitcoinTransactionForm(forms.ModelForm):
    # Campo para seleccionar modo de entrada
    INPUT_MODES = [
        ('usd_auto', 'USD Automático (ingresa USD, calcula BTC)'),
        ('btc_auto', 'BTC Automático (ingresa BTC, calcula USD)'),
        ('manual', 'Manual (ingresa todos los campos)'),
    ]
    input_mode = forms.ChoiceField(
        choices=INPUT_MODES,
        widget=forms.RadioSelect(attrs={"class": "form-check-input"}),
        initial='usd_auto',
        required=True,
        label="Modo de entrada"
    )
    
    date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        initial=now().date(),
    )

    class Meta:
        model = BitcoinTransaction
        fields = [
            "transaction_type",
            "usd_amount",
            "btc_amount",
            "commission_usd",
            "btc_price_at_transaction",
            "date",
        ]
        labels = {
            "transaction_type":        "Tipo de transacción",
            "usd_amount":              "Monto en USD",
            "btc_amount":              "Cantidad en BTC",
            "commission_usd":          "Comisión (USD)",
            "btc_price_at_transaction": "Precio de BTC al momento",
        }
        widgets = {
            "transaction_type": forms.Select(attrs={"class": "form-select"}),
            "usd_amount": forms.NumberInput(attrs={"class": "form-control"}),
            "btc_amount": forms.NumberInput(attrs={"class": "form-control"}),
            "commission_usd": forms.NumberInput(attrs={"class": "form-control"}),
            "btc_price_at_transaction": forms.NumberInput(attrs={"class": "form-control"}),
        }

    # ============================================================
    # VALIDACIONES
    # ============================================================

    def clean_usd_amount(self):
        usd = self.cleaned_data.get("usd_amount")

        if usd is None or usd <= 0:
            raise forms.ValidationError("El monto en USD debe ser positivo.")

        if usd > Decimal("10000000"):
            raise forms.ValidationError("El monto en USD es demasiado alto.")

        return usd

    def clean_btc_amount(self):
        btc = self.cleaned_data.get("btc_amount")

        if btc is None or btc <= Decimal("0"):
            raise forms.ValidationError("El monto en BTC debe ser positivo.")

        if btc < Decimal("0.00000001"):
            raise forms.ValidationError("El monto mínimo es 1 satoshi (0.00000001 BTC).")

        if btc > Decimal("21000000"):
            raise forms.ValidationError("El monto en BTC excede el máximo posible.")

        return btc

    def clean_commission_usd(self):
        commission = self.cleaned_data.get("commission_usd")

        if commission is None or commission < 0:
            raise forms.ValidationError("La comisión no puede ser negativa.")

        return commission

    def clean_btc_price_at_transaction(self):
        price = self.cleaned_data.get("btc_price_at_transaction")

        if price is None or price <= 0:
            raise forms.ValidationError("El precio de BTC debe ser positivo.")

        if price > Decimal("10000000"):
            raise forms.ValidationError("El precio de BTC es demasiado alto.")

        return price

    def __init__(self, *args, **kwargs):
        # Aceptamos un parámetro opcional `user` para validar ventas
        self.user = kwargs.pop("user", None)
        self.input_mode = kwargs.pop("input_mode", "usd_auto")
        super().__init__(*args, **kwargs)


    def clean(self):
        """
        Validaciones cruzadas según el modo de entrada:
        - USD Auto: requiere USD, valida precio y comisión
        - BTC Auto: requiere BTC, valida precio y comisión
        - Manual: requiere todos los campos, sin validar consistencia USD ≈ BTC × precio
        - Venta: no vender más BTC del que se tiene (todos los modos)
        """
        cleaned = super().clean()

        usd = cleaned.get("usd_amount")
        btc = cleaned.get("btc_amount")
        commission = cleaned.get("commission_usd")
        price = cleaned.get("btc_price_at_transaction")
        tx_type = cleaned.get("transaction_type")
        input_mode = cleaned.get("input_mode", self.input_mode)

        # Validar según el modo de entrada
        if input_mode == "usd_auto":
            # Debe tener USD, precio y comisión
            if not usd or usd <= 0:
                self.add_error("usd_amount", "Debes ingresar un monto en USD.")
            if not price or price <= 0:
                self.add_error("btc_price_at_transaction", "Debes ingresar el precio de BTC.")
            if not commission or commission < 0:
                self.add_error("commission_usd", "Debes ingresar la comisión (puede ser 0).")

        elif input_mode == "btc_auto":
            # Debe tener BTC, precio y comisión
            if not btc or btc <= 0:
                self.add_error("btc_amount", "Debes ingresar una cantidad en BTC.")
            if not price or price <= 0:
                self.add_error("btc_price_at_transaction", "Debes ingresar el precio de BTC.")
            if not commission or commission < 0:
                self.add_error("commission_usd", "Debes ingresar la comisión (puede ser 0).")

        elif input_mode == "manual":
            # Debe tener TODOS los campos sin validar consistencia
            if not usd or usd <= 0:
                self.add_error("usd_amount", "Debes ingresar un monto en USD.")
            if not btc or btc <= 0:
                self.add_error("btc_amount", "Debes ingresar una cantidad en BTC.")
            if not price or price <= 0:
                self.add_error("btc_price_at_transaction", "Debes ingresar el precio de BTC.")
            if not commission or commission < 0:
                self.add_error("commission_usd", "Debes ingresar la comisión (puede ser 0).")
            # En modo manual, NO validamos consistencia USD ≈ BTC × precio
            return cleaned

        # Validación de consistencia USD ≈ BTC × precio (SOLO para modos automáticos)
        if input_mode in ["usd_auto", "btc_auto"] and all([usd, btc, price, commission, tx_type]):
            calculated_usd = btc * price
            tolerance = calculated_usd * Decimal("0.05")  # 5%

            if abs(usd - calculated_usd) > tolerance:
                self.add_error(
                    "usd_amount",
                    (
                        f"Los montos no coinciden: {btc} BTC × ${price} = "
                        f"${calculated_usd:.2f}, pero ingresaste ${usd}. "
                        "Verifica los datos."
                    ),
                )

        # Validación de venta: no vender más BTC del que se tiene (todos los modos)
        if tx_type == BitcoinTransaction.SELL and btc and btc > 0:
            user_for_check = getattr(self, "user", None) or getattr(self.instance, "user", None)

            if user_for_check is None:
                self.add_error(
                    "btc_amount",
                    "No se puede validar la venta (usuario desconocido).",
                )
            else:
                btc_total, _, _ = get_user_btc_totals(user_for_check)

                if btc > btc_total:
                    self.add_error(
                        "btc_amount",
                        f"No puedes vender {btc} BTC. Solo tienes {btc_total} BTC disponibles.",
                    )

        return cleaned
