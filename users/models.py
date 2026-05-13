import secrets
import base64
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from datetime import timedelta

CURRENCY_CHOICES = [
    ("USD", "USD — Dólar estadounidense"),
    ("MXN", "MXN — Peso mexicano"),
    ("EUR", "EUR — Euro"),
    ("GBP", "GBP — Libra esterlina"),
    ("CAD", "CAD — Dólar canadiense"),
    ("ARS", "ARS — Peso argentino"),
    ("COP", "COP — Peso colombiano"),
    ("CLP", "CLP — Peso chileno"),
    ("PEN", "PEN — Sol peruano"),
    ("BRL", "BRL — Real brasileño"),
]


class User(AbstractUser):
    """Custom user model extending AbstractUser with theme, currency, and TOTP 2FA fields."""
    THEME_CHOICES = (
        ("light", "Light"),
        ("dark",  "Dark"),
    )
    theme          = models.CharField(max_length=10, choices=THEME_CHOICES, default="light")
    email_verified = models.BooleanField(default=False)
    currency       = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default="USD")


    # 2FA — TOTP (compatible con Google Authenticator, Authy, etc.)
    totp_secret    = models.CharField(max_length=64, blank=True, default="")
    totp_enabled   = models.BooleanField(default=False)

    def __str__(self):
        return self.username

    def generate_totp_secret(self) -> str:
        """Genera y guarda un nuevo secreto TOTP en base32."""
        raw = secrets.token_bytes(20)
        self.totp_secret = base64.b32encode(raw).decode("utf-8")
        return self.totp_secret


class EmailVerificationToken(models.Model):
    """Token de un solo uso para verificar el correo del usuario."""
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name="verification_tokens")
    token      = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    used       = models.BooleanField(default=False)

    EXPIRY_HOURS = 24

    class Meta:
        ordering = ["-created_at"]

    def is_valid(self):
        """Return True if this verification token is still usable.

            The operation is:
                1. Return False if the token has already been used.
                2. Compute expiry = created_at + EXPIRY_HOURS.
                3. Return True only if the current time is before expiry.
        """
        if self.used:
            return False
        expiry = self.created_at + timedelta(hours=self.EXPIRY_HOURS)
        return timezone.now() < expiry

    @classmethod
    def create_for_user(cls, user):
        """Invalida tokens anteriores y crea uno nuevo."""
        cls.objects.filter(user=user, used=False).update(used=True)
        return cls.objects.create(
            user=user,
            token=secrets.token_urlsafe(48),
        )

    def __str__(self):
        return f"Token verificación para {self.user.username}"
