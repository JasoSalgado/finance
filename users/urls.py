from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Autenticación
    path("register/",     views.register,         name="register"),
    path("login/",        views.login_view,        name="login"),
    path("logout/",       views.logout_view,       name="logout"),
    path("profile/",         views.profile,          name="profile"),
    path("change-password/", views.change_password,  name="change_password"),
    path("toggle-theme/",    views.toggle_theme_view, name="toggle_theme"),
    path("change-currency/", views.change_currency,   name="change_currency"),

    # Modo demo
    path("demo/",            views.demo_login,        name="demo_login"),

    # Verificación de email
    path("verify-email/<str:token>/", views.verify_email,              name="verify_email"),
    path("resend-verification/",      views.resend_verification_email,  name="resend_verification"),

    # 2FA — TOTP
    path("2fa/setup/",    views.totp_setup,    name="totp_setup"),
    path("2fa/confirm/",  views.totp_confirm,  name="totp_confirm"),
    path("2fa/disable/",  views.totp_disable,  name="totp_disable"),
    path("2fa/verify/",   views.totp_verify,   name="totp_verify"),

    # Audit log
    path("audit-log/",    views.audit_log,     name="audit_log"),

    # Recuperación de contraseña (vistas built-in de Django)
    path("password-reset/",
         auth_views.PasswordResetView.as_view(
             template_name="users/password_reset.html",
             email_template_name="users/email/password_reset_email.txt",
             html_email_template_name="users/email/password_reset_email.html",
             subject_template_name="users/email/password_reset_subject.txt",
             success_url="/users/password-reset/done/",
         ),
         name="password_reset"),

    path("password-reset/done/",
         auth_views.PasswordResetDoneView.as_view(
             template_name="users/password_reset_done.html",
         ),
         name="password_reset_done"),

    path("password-reset/confirm/<uidb64>/<token>/",
         auth_views.PasswordResetConfirmView.as_view(
             template_name="users/password_reset_confirm.html",
             success_url="/users/password-reset/complete/",
         ),
         name="password_reset_confirm"),

    path("password-reset/complete/",
         auth_views.PasswordResetCompleteView.as_view(
             template_name="users/password_reset_complete.html",
         ),
         name="password_reset_complete"),
]
