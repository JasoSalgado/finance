from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import password_validation
from .models import User, CURRENCY_CHOICES


class UserRegisterForm(UserCreationForm):
    """
    Formulario de registro limpio.
    - Oculta los help_text de validación de contraseña (se muestran solo al error).
    - Añade clases Bootstrap y placeholders.
    """
    username = forms.CharField(
        label="Nombre de usuario",
        max_length=150,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Ej: juan_perez",
            "autocomplete": "username",
        }),
    )
    email = forms.EmailField(
        label="Correo electrónico",
        required=True,
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "tu@correo.com",
            "autocomplete": "email",
        }),
    )
    password1 = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Mínimo 8 caracteres",
            "autocomplete": "new-password",
            "id": "id_password1",
        }),
        help_text="",   # Ocultamos el help_text — solo se muestra al error
    )
    password2 = forms.CharField(
        label="Confirmar contraseña",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Repite la contraseña",
            "autocomplete": "new-password",
        }),
        help_text="",
    )

    class Meta:
        model  = User
        fields = ("username", "email")


class UserLoginForm(AuthenticationForm):
    pass


class CurrencyForm(forms.ModelForm):
    """Formulario para cambiar la moneda preferida del usuario."""
    class Meta:
        model  = User
        fields = ["currency"]
        labels = {"currency": "Moneda preferida"}
        widgets = {"currency": forms.Select(attrs={"class": "form-select"})}



class ChangePasswordForm(forms.Form):
    """Cambio de contraseña sin email — requiere la contraseña actual."""
    current_password = forms.CharField(
        label="Contraseña actual",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Tu contraseña actual",
            "autocomplete": "current-password",
        }),
    )
    new_password1 = forms.CharField(
        label="Nueva contraseña",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Mínimo 8 caracteres",
            "autocomplete": "new-password",
        }),
        help_text="",
    )
    new_password2 = forms.CharField(
        label="Confirmar nueva contraseña",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Repite la nueva contraseña",
            "autocomplete": "new-password",
        }),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_current_password(self):
        pwd = self.cleaned_data.get("current_password")
        if not self.user.check_password(pwd):
            raise forms.ValidationError("La contraseña actual es incorrecta.")
        return pwd

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("new_password1")
        p2 = cleaned.get("new_password2")
        if p1 and p2 and p1 != p2:
            self.add_error("new_password2", "Las contraseñas no coinciden.")
        if p1:
            try:
                password_validation.validate_password(p1, self.user)
            except forms.ValidationError as e:
                self.add_error("new_password1", e)
        return cleaned

    def save(self):
        self.user.set_password(self.cleaned_data["new_password1"])
        self.user.save(update_fields=["password"])
        return self.user
