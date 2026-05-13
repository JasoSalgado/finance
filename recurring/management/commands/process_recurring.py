# recurring/management/commands/process_recurring.py
"""
Genera las transacciones recurrentes para la fecha indicada (por defecto hoy).

Uso:
    python3 manage.py process_recurring
    python3 manage.py process_recurring --date 2025-12-01

Configura en cron para ejecutarse diariamente:
    0 6 * * * /path/to/venv/bin/python /path/to/manage.py process_recurring
"""
from datetime import date
from django.core.management.base import BaseCommand
from recurring.services import process_all_recurring


class Command(BaseCommand):
    help = "Genera las transacciones recurrentes que corresponden a la fecha indicada."

    def add_arguments(self, parser):
        parser.add_argument(
            "--date",
            type=str,
            default=None,
            help="Fecha en formato YYYY-MM-DD (por defecto: hoy)",
        )

    def handle(self, *args, **options):
        if options["date"]:
            target = date.fromisoformat(options["date"])
        else:
            target = date.today()

        self.stdout.write(f"Procesando recurrentes para {target}…")
        result = process_all_recurring(target)
        self.stdout.write(self.style.SUCCESS(
            f"✓ {result['generated']} transacciones generadas para {result['users']} usuario(s)."
        ))
