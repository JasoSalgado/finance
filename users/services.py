import logging
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings

logger = logging.getLogger(__name__)


def toggle_theme(user):
    """Toggle the user's UI theme between 'light' and 'dark' and persist it.

        The operation is:
            1. If current theme is 'light', set to 'dark'; otherwise set to 'light'.
            2. Save the user object.
            3. Return the new theme string.
    """
    user.theme = "dark" if user.theme == "light" else "light"
    user.save()
    return user.theme


def send_verification_email(user, request):
    """
    Crea un token de verificación y envía el email al usuario.
    Retorna True si se envió correctamente, False si hubo error.
    """
    from .models import EmailVerificationToken

    try:
        token_obj = EmailVerificationToken.create_for_user(user)
        verify_url = request.build_absolute_uri(
            f"/users/verify-email/{token_obj.token}/"
        )

        subject = "Verifica tu correo — Finance App"
        html_message = render_to_string("users/email/verification_email.html", {
            "user":       user,
            "verify_url": verify_url,
            "expiry_hours": EmailVerificationToken.EXPIRY_HOURS,
        })
        plain_message = strip_tags(html_message)

        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        logger.info("Email de verificación enviado a usuario %s (%s)", user.id, user.email)
        return True

    except Exception as e:
        logger.error("Error enviando email de verificación a usuario %s: %s", user.id, e, exc_info=True)
        return False


def send_password_reset_email(user, reset_url):
    """
    Envía el email de recuperación de contraseña.
    Django genera el token y la URL; nosotros solo enviamos el email con nuestro template.
    """
    try:
        subject = "Recupera tu contraseña — Finance App"
        html_message = render_to_string("users/email/password_reset_email.html", {
            "user":      user,
            "reset_url": reset_url,
        })
        plain_message = strip_tags(html_message)

        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        logger.info("Email de recuperación enviado a usuario %s", user.id)
        return True

    except Exception as e:
        logger.error("Error enviando email de recuperación a usuario %s: %s", user.id, e, exc_info=True)
        return False
