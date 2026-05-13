# core/management/commands/send_weekly_summary.py
"""
Envía el resumen semanal por email a todos los usuarios activos.

Uso:
    python3 manage.py send_weekly_summary
    python3 manage.py send_weekly_summary --username juan   # Solo un usuario

Configura en cron para ejecutarse cada lunes a las 8am:
    0 8 * * 1 /path/to/venv/bin/python /path/to/manage.py send_weekly_summary
"""
from django.core.management.base import BaseCommand
from core.notifications import send_all_weekly_summaries, send_weekly_summary


class Command(BaseCommand):
    help = "Envía el resumen financiero semanal por email."

    def add_arguments(self, parser):
        parser.add_argument(
            "--username",
            type=str,
            default=None,
            help="Enviar solo al usuario con este username (para pruebas).",
        )

    def handle(self, *args, **options):
        if options["username"]:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            try:
                user = User.objects.get(username=options["username"])
                ok   = send_weekly_summary(user)
                if ok:
                    self.stdout.write(self.style.SUCCESS(f"✓ Resumen enviado a {user.email}"))
                else:
                    self.stdout.write(self.style.WARNING(f"No se pudo enviar (sin email o error)."))
            except User.DoesNotExist:
                self.stderr.write(f"Usuario '{options['username']}' no encontrado.")
        else:
            self.stdout.write("Enviando resúmenes semanales…")
            result = send_all_weekly_summaries()
            self.stdout.write(self.style.SUCCESS(
                f"✓ {result['sent']} enviados · {result['skipped']} omitidos · {result['errors']} errores"
            ))
