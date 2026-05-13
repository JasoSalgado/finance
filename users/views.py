# apps/users/views.py
"""
Users Views - Autenticación y gestión de usuarios
Refactorizado con seguridad y mejores prácticas
"""
import logging
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters


from .forms import UserRegisterForm, UserLoginForm, ChangePasswordForm
from .services import toggle_theme, send_verification_email
from core.utils import log_user_action, add_error_message
from core.ratelimit import ratelimit

User = get_user_model()

logger = logging.getLogger(__name__)


@ratelimit(key="ip", rate="10/h", group="register")
@sensitive_post_parameters('password1', 'password2')
@never_cache
def register(request):
    """
    Registro de nuevo usuario con validaciones de seguridad
    
    Features:
    - Validación de contraseña robusta
    - Prevención de registro duplicado
    - Login automático post-registro
    - Logging de seguridad
    """
    # Si ya está autenticado, redirigir
    if request.user.is_authenticated:
        logger.info(
            f"Usuario autenticado {request.user.id} intentó acceder a registro"
        )
        return redirect("dashboard:overview")
    
    if request.method == "POST":
        form = UserRegisterForm(request.POST)
        
        try:
            if form.is_valid():
                # Validaciones adicionales
                username = form.cleaned_data.get('username')
                email = form.cleaned_data.get('email')
                
                # Verificar que el username no esté tomado (doble verificación)
                if User.objects.filter(username=username).exists():
                    form.add_error(
                        'username',
                        'Este nombre de usuario ya está en uso.'
                    )
                    logger.warning(
                        f"Intento de registro con username existente: {username}"
                    )
                    messages.error(request, "El nombre de usuario ya está en uso.")
                    return render(request, "users/register.html", {"form": form})
                
                # Verificar email único
                if email and User.objects.filter(email=email).exists():
                    form.add_error(
                        'email',
                        'Este email ya está registrado.'
                    )
                    logger.warning(
                        f"Intento de registro con email existente: {email}"
                    )
                    messages.error(request, "Este email ya está registrado.")
                    return render(request, "users/register.html", {"form": form})
                
                # Crear usuario con transacción atómica
                with transaction.atomic():
                    user = form.save()

                    # Guardar tema seleccionado en el registro
                    theme_choice = request.POST.get("theme", "light")
                    if theme_choice in ("light", "dark"):
                        user.theme = theme_choice
                        user.save(update_fields=["theme"])

                    # Login automático
                    login(request, user)

                    # Enviar email de verificación si tiene correo
                    if user.email:
                        sent = send_verification_email(user, request)
                        if sent:
                            messages.info(
                                request,
                                f"Te enviamos un correo a {user.email} para verificar tu cuenta."
                            )
                        else:
                            messages.warning(
                                request,
                                "No se pudo enviar el correo de verificación. Puedes reenviarlo desde tu perfil."
                            )

                    # Logging de seguridad
                    log_user_action(
                        user=user,
                        action='CREATE',
                        obj_type='User',
                        obj_id=user.id,
                        description=f"Nuevo usuario registrado: {username}"
                    )

                    logger.info(
                        f"Usuario registrado exitosamente - ID: {user.id}, "
                        f"Username: {username}"
                    )

                    messages.success(
                        request,
                        f"¡Bienvenido {user.username}! Tu cuenta ha sido creada exitosamente."
                    )

                    return redirect("dashboard:overview")
                    
            else:
                # Formulario inválido
                logger.warning(
                    f"Formulario de registro inválido: {form.errors.as_json()}"
                )
                messages.error(
                    request,
                    "Por favor corrige los errores en el formulario."
                )
                
        except Exception as e:
            logger.error(
                f"Error en registro de usuario: {e}",
                exc_info=True
            )
            messages.error(
                request,
                "Error al crear la cuenta. Por favor intenta de nuevo."
            )
    
    else:
        # GET request
        form = UserRegisterForm()
    
    return render(request, "users/register.html", {"form": form})


@ratelimit(key="ip", rate="10/m", group="login")
@sensitive_post_parameters('password')
@never_cache
def login_view(request):
    """
    Inicio de sesion con proteccion basica contra fuerza bruta.
    Se bloquea la sesion tras 5 intentos fallidos consecutivos (15 min).
    Para rate limiting avanzado en produccion usar django-ratelimit o nginx.
    """
    if request.user.is_authenticated:
        return redirect("dashboard:overview")

    import time as _time
    failed_attempts = request.session.get('login_failed_attempts', 0)
    lockout_until = request.session.get('login_lockout_until', 0)
    now = _time.time()

    if lockout_until and now < lockout_until:
        remaining = int((lockout_until - now) / 60) + 1
        messages.error(request, f"Demasiados intentos fallidos. Intenta en {remaining} minuto(s).")
        return render(request, "users/login.html", {"form": UserLoginForm(), "locked_out": True})

    if request.method == "POST":
        form = UserLoginForm(request, data=request.POST)
        try:
            if form.is_valid():
                user = form.get_user()
                if not user.is_active:
                    logger.warning(f"Intento de login con usuario inactivo: {user.username}")
                    messages.error(request, "Esta cuenta esta desactivada. Contacta soporte.")
                    return render(request, "users/login.html", {"form": form})

                request.session.pop('login_failed_attempts', None)
                request.session.pop('login_lockout_until', None)
                # Redirigir a verificación 2FA si está habilitado
                if getattr(user, 'totp_enabled', False):
                    request.session['totp_pending_user_id'] = user.pk
                    return redirect('users:totp_verify')
                login(request, user)
                log_user_action(
                    user=user, action='LOGIN', obj_type='Session', obj_id=0,
                    description=f"Login desde IP: {request.META.get('REMOTE_ADDR', 'unknown')}"
                )
                logger.info(f"Login exitoso - Usuario: {user.id}")
                messages.success(request, f"Bienvenido de vuelta, {user.username}!")
                next_url = request.POST.get('next') or request.GET.get('next')
                if next_url and next_url.startswith('/'):
                    return redirect(next_url)
                return redirect("dashboard:overview")
            else:
                failed_attempts += 1
                request.session['login_failed_attempts'] = failed_attempts
                if failed_attempts >= 5:
                    request.session['login_lockout_until'] = now + 900
                    request.session['login_failed_attempts'] = 0
                username = request.POST.get('username', 'unknown')
                logger.warning(f"Login fallido ({failed_attempts}/5) - Username: {username}")
                messages.error(request, "Usuario o contrasena incorrectos.")
        except Exception as e:
            logger.error(f"Error en login: {e}", exc_info=True)
            messages.error(request, "Error al iniciar sesion. Intenta de nuevo.")
    else:
        form = UserLoginForm()

    return render(request, "users/login.html", {"form": form})

@login_required
@never_cache
def logout_view(request):
    """
    Cierre de sesión seguro
    
    Features:
    - Limpieza de sesión
    - Logging de seguridad
    - Prevención de cache
    """
    try:
        user_id = request.user.id
        username = request.user.username
        
        # Logging de seguridad
        log_user_action(
            user=request.user,
            action='LOGOUT',
            obj_type='Session',
            obj_id=0,
            description=f"Cierre de sesión desde IP: {request.META.get('REMOTE_ADDR', 'unknown')}"
        )
        
        logger.info(
            f"Logout - Usuario: {user_id}, IP: {request.META.get('REMOTE_ADDR', 'unknown')}"
        )
        
        # Cerrar sesión
        logout(request)
        
        messages.success(request, f"Hasta pronto, {username}. Has cerrado sesión correctamente.")
        
    except Exception as e:
        logger.error(
            f"Error en logout: {e}",
            exc_info=True
        )
        logout(request)  # Forzar logout de todas formas
        messages.info(request, "Sesión cerrada.")
    
    return redirect("users:login")


@login_required
def profile(request):
    """
    Perfil del usuario con estadísticas
    
    Features:
    - Información del usuario
    - Estadísticas de uso
    - Configuraciones de cuenta
    """
    try:
        user = request.user
        
        # Obtener estadísticas del usuario de forma segura
        try:
            from goals.models import Goal
            from expenses.models import Expense
            from income.models import Income
            
            total_goals = Goal.objects.filter(user=user).count()
            total_expenses = Expense.objects.filter(user=user).count()
            total_income = Income.objects.filter(user=user).count()
            
            stats = {
                'total_goals': total_goals,
                'total_expenses': total_expenses,
                'total_income': total_income,
                'total_transactions': total_expenses + total_income,
            }
            
        except Exception as e:
            logger.warning(
                f"Error obteniendo estadísticas de usuario {user.id}: {e}"
            )
            stats = {
                'error': True,
                'total_goals': 0,
                'total_expenses': 0,
                'total_income': 0,
            }
        
        context = {
            'user': user,
            'stats': stats,
            'pw_form': None,  # formulario inline de contraseña (None = sin errores previos)
        }
        
        return render(request, "users/profile.html", context)
        
    except Exception as e:
        logger.error(
            f"Error en perfil de usuario {request.user.id}: {e}",
            exc_info=True
        )
        add_error_message(request)
        return redirect("dashboard:overview")


@login_required
@sensitive_post_parameters('current_password', 'new_password1', 'new_password2')
@never_cache
def change_password(request):
    """
    Cambia la contraseña del usuario autenticado.
    Requiere la contraseña actual para confirmar identidad.
    """
    from django.contrib.auth import update_session_auth_hash
    form = ChangePasswordForm(user=request.user, data=request.POST or None)

    if request.method == "POST":
        if form.is_valid():
            form.save()
            # Mantiene la sesión activa tras el cambio
            update_session_auth_hash(request, request.user)
            log_user_action(
                user=request.user,
                action="PASSWORD_CHANGE",
                obj_type="User",
                obj_id=request.user.id,
                description="Contraseña cambiada desde perfil.",
            )
            add_success_message(request, "Contraseña", "updated")
            return redirect("users:profile")

    return render(request, "users/change_password.html", {"form": form})


@login_required
@transaction.atomic
def toggle_theme_view(request):
    """
    Cambia el tema del usuario (dark/light mode)
    
    Features:
    - Cambio persistente en BD
    - Redirección a página anterior
    """
    try:
        # Llamar al servicio de toggle theme
        new_theme = toggle_theme(request.user)
        
        logger.info(
            f"Tema cambiado - Usuario: {request.user.id}, Nuevo tema: {new_theme}"
        )
        
        theme_name = "oscuro" if new_theme == "dark" else "claro"
        messages.success(
            request,
            f"Tema cambiado a modo {theme_name}."
        )
        
    except Exception as e:
        logger.error(
            f"Error al cambiar tema para usuario {request.user.id}: {e}",
            exc_info=True
        )
        messages.error(
            request,
            "Error al cambiar el tema. Por favor intenta de nuevo."
        )
    
    # Redirigir a la página anterior de forma segura
    referer = request.META.get("HTTP_REFERER")
    
    if referer and referer.startswith(request.scheme + '://'):
        return redirect(referer)
    else:
        return redirect("dashboard:overview")

# ─────────────────────────────────────────────
# Verificación de email
# ─────────────────────────────────────────────

@login_required
def resend_verification_email(request):
    """Reenvía el email de verificación al usuario autenticado."""
    user = request.user
    if user.email_verified:
        messages.info(request, "Tu correo ya está verificado.")
        return redirect("dashboard:overview")

    if not user.email:
        messages.error(request, "No tienes un correo registrado.")
        return redirect("users:profile")

    sent = send_verification_email(user, request)
    if sent:
        messages.success(request, f"Correo de verificación enviado a {user.email}.")
    else:
        messages.error(request, "No se pudo enviar el correo. Intenta de nuevo.")

    return redirect("dashboard:overview")


def verify_email(request, token):
    """Procesa el link de verificación de email."""
    from .models import EmailVerificationToken

    try:
        token_obj = EmailVerificationToken.objects.select_related("user").get(token=token)
    except EmailVerificationToken.DoesNotExist:
        messages.error(request, "El link de verificación no es válido.")
        return redirect("users:login")

    if not token_obj.is_valid():
        messages.error(request, "El link de verificación ha expirado. Solicita uno nuevo.")
        return redirect("users:login")

    user = token_obj.user
    user.email_verified = True
    user.save(update_fields=["email_verified"])
    token_obj.used = True
    token_obj.save(update_fields=["used"])

    log_user_action(
        user=user, action="VERIFY_EMAIL", obj_type="User", obj_id=user.id,
        description="Email verificado correctamente"
    )
    logger.info("Email verificado para usuario %s", user.id)

    # Autologin si no está autenticado
    if not request.user.is_authenticated:
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")

    messages.success(request, "¡Tu correo ha sido verificado correctamente!")
    return redirect("dashboard:overview")

# ─────────────────────────────────────────────
# Modo demo
# ─────────────────────────────────────────────

def demo_login(request):
    """Crea (o reutiliza) la cuenta demo y hace login automático."""
    from core.ratelimit import is_rate_limited
    if is_rate_limited(request, key="ip", rate="10/h", group="demo_login"):
        from django.contrib import messages as _msg
        _msg.error(request, "Demasiados intentos. Espera un momento.")
        return redirect("users:login")
    import subprocess, sys
    from django.contrib.auth import login

    DemoUser = get_user_model()
    DEMO_USERNAME = "demo"
    DEMO_PASSWORD = "demo1234"

    try:
        user, created = DemoUser.objects.get_or_create(
            username=DEMO_USERNAME,
            defaults={"email": "demo@financeapp.local", "email_verified": True},
        )
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save()
            # Cargar datos demo via management command
            from django.core.management import call_command
            call_command("load_demo_data", username=DEMO_USERNAME, verbosity=0)
            logger.info("Cuenta demo creada y datos cargados")

        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.info(request, "Estás usando la cuenta de demostración. Los datos son ficticios.")
        return redirect("dashboard:overview")

    except Exception as e:
        logger.error("Error en demo_login: %s", e, exc_info=True)
        messages.error(request, "No se pudo activar el modo demo. Intenta de nuevo.")
        return redirect("users:login")

@login_required
def change_currency(request):
    """Cambia la moneda preferida del usuario."""
    from .forms import CurrencyForm
    if request.method == 'POST':
        form = CurrencyForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, f'Moneda cambiada a {request.user.currency}.')
            return redirect('users:profile')
    else:
        form = CurrencyForm(instance=request.user)
    return render(request, 'users/change_currency.html', {'form': form})



# ═══════════════════════════════════════════════════════════════
# 2FA — TOTP
# ═══════════════════════════════════════════════════════════════

@login_required
@never_cache
def totp_setup(request):
    """
    Paso 1: Genera el secreto TOTP y muestra el QR para que el usuario
    lo escanee con su app autenticadora.
    """
    from .totp import get_totp_uri, get_qr_data_url, generate_totp

    user = request.user

    # Si ya tiene 2FA activo, redirigir a desactivar
    if user.totp_enabled:
        messages.info(request, "Ya tienes 2FA activado. Desactívalo primero si quieres reconfigurarlo.")
        return redirect("users:totp_disable")

    # Generar (o reusar) secreto pendiente de confirmar
    if not user.totp_secret:
        user.generate_totp_secret()
        user.save(update_fields=["totp_secret"])

    totp_uri  = get_totp_uri(user.totp_secret, user.username)
    qr_data   = get_qr_data_url(totp_uri)

    return render(request, "users/totp_setup.html", {
        "secret":   user.totp_secret,
        "totp_uri": totp_uri,
        "qr_data":  qr_data,
    })


@login_required
@never_cache
def totp_confirm(request):
    """
    Paso 2: Confirma que el usuario escaneó correctamente el QR
    verificando un código válido.
    """
    from .totp import verify_totp

    user = request.user
    if user.totp_enabled:
        return redirect("users:profile")

    if request.method == "POST":
        code = request.POST.get("code", "").strip()
        if verify_totp(user.totp_secret, code):
            user.totp_enabled = True
            user.save(update_fields=["totp_enabled"])
            log_user_action(user, "2FA_ENABLED", "El usuario activó autenticación de dos factores")
            messages.success(request, "✓ Autenticación de dos factores activada correctamente.")
            return redirect("users:profile")
        else:
            messages.error(request, "Código incorrecto. Verifica la hora de tu dispositivo e intenta de nuevo.")

    return render(request, "users/totp_confirm.html")


@login_required
def totp_disable(request):
    """Desactiva 2FA tras confirmar con contraseña."""

    user = request.user
    if not user.totp_enabled:
        return redirect("users:profile")

    if request.method == "POST":
        password = request.POST.get("password", "")
        if user.check_password(password):
            user.totp_enabled = False
            user.totp_secret  = ""
            user.save(update_fields=["totp_enabled", "totp_secret"])
            log_user_action(user, "2FA_DISABLED", "El usuario desactivó autenticación de dos factores")
            messages.success(request, "2FA desactivado.")
            return redirect("users:profile")
        else:
            messages.error(request, "Contraseña incorrecta.")

    return render(request, "users/totp_disable.html")


@sensitive_post_parameters("code")
@never_cache
def totp_verify(request):
    """
    Pantalla de verificación 2FA durante el login.
    Se muestra cuando el usuario tiene 2FA activo y ya ingresó su contraseña.
    El user_id se guarda en sesión hasta que confirme el código.
    """
    from .totp import verify_totp

    pending_user_id = request.session.get("totp_pending_user_id")
    if not pending_user_id:
        return redirect("users:login")

    if request.method == "POST":
        try:
            user = User.objects.get(pk=pending_user_id)
        except User.DoesNotExist:
            return redirect("users:login")

        code = request.POST.get("code", "").strip()
        if verify_totp(user.totp_secret, code):
            del request.session["totp_pending_user_id"]
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            log_user_action(user, "LOGIN_2FA", f"Login con 2FA exitoso desde {request.META.get('REMOTE_ADDR', '?')}")
            return redirect("dashboard:overview")
        else:
            messages.error(request, "Código incorrecto. Intenta de nuevo.")

    return render(request, "users/totp_verify.html")


# ═══════════════════════════════════════════════════════════════
# Audit Log visible para el usuario
# ═══════════════════════════════════════════════════════════════

@login_required
def audit_log(request):
    """Muestra el historial de acciones del usuario actual."""
    from core.models import SystemLog
    from django.core.paginator import Paginator

    logs_qs = SystemLog.objects.filter(user=request.user).order_by("-created_at")
    paginator   = Paginator(logs_qs, 25)
    page_number = request.GET.get("page", 1)
    page_obj    = paginator.get_page(page_number)

    return render(request, "users/audit_log.html", {"page_obj": page_obj})
