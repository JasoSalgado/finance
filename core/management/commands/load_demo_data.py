# core/management/commands/load_demo_data.py
"""
Comando para cargar datos de demostración en una cuenta de usuario.

Uso:
    python3 manage.py load_demo_data --username demo
    python3 manage.py load_demo_data --username demo --clear
"""
import random
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model

User = get_user_model()

INCOME_DATA = [
    ("Salario",       3500, "Salario mensual empresa"),
    ("Salario",       3500, "Salario mensual empresa"),
    ("Salario",       3500, "Salario mensual empresa"),
    ("Salario",       3500, "Salario mensual empresa"),
    ("Salario",       3500, "Salario mensual empresa"),
    ("Salario",       3500, "Salario mensual empresa"),
    ("Freelance",      800, "Proyecto diseño web"),
    ("Freelance",      600, "Consultoría mensual"),
    ("Freelance",      950, "Desarrollo app móvil"),
    ("Inversiones",    150, "Dividendos ETF"),
    ("Inversiones",    220, "Intereses cuenta ahorro"),
    ("Bonificación",   400, "Bono trimestral"),
    ("Ventas",         180, "Venta artículos usados"),
]

EXPENSE_DATA = [
    ("Renta",          1200, "Renta departamento"),
    ("Renta",          1200, "Renta departamento"),
    ("Renta",          1200, "Renta departamento"),
    ("Comida",          320, "Supermercado semanal"),
    ("Comida",          280, "Mercado y frutas"),
    ("Comida",          310, "Supermercado mensual"),
    ("Comida",          290, "Supermercado semanal"),
    ("Transporte",      180, "Gasolina mensual"),
    ("Transporte",      160, "Uber y taxi"),
    ("Entretenimiento", 120, "Netflix, Spotify"),
    ("Entretenimiento",  90, "Cine y salidas"),
    ("Entretenimiento", 140, "Videojuegos"),
    ("Salud",           200, "Seguro médico"),
    ("Salud",            80, "Farmacia"),
    ("Ropa",            150, "Ropa temporada"),
    ("Ropa",             90, "Calzado"),
    ("Servicios",        80, "Internet y teléfono"),
    ("Servicios",        60, "Electricidad y agua"),
    ("Servicios",        45, "Plataformas streaming"),
    ("Educación",       250, "Curso online"),
    ("Educación",       180, "Libros y materiales"),
    ("Restaurantes",    180, "Comidas fuera"),
    ("Restaurantes",    120, "Cafeterías y lunch"),
    ("Gimnasio",         65, "Membresía gym mensual"),
    ("Mascotas",         90, "Veterinario y comida"),
]

GOALS_DATA = [
    ("Fondo de emergencia", 10000,  6500),
    ("Vacaciones Europa",    3000,   900),
    ("Laptop nueva",         1500,  1500),
    ("Auto propio",         20000,  3200),
    ("Curso maestría",       5000,  1100),
]

# Transacciones BTC: (tipo, btc_amount, precio_btc_al_momento, commission)
BTC_DATA = [
    ("BUY",  "0.05000000", 28500, 12.50),
    ("BUY",  "0.03000000", 32000,  9.00),
    ("SELL", "0.02000000", 41000,  8.00),
    ("BUY",  "0.04000000", 38500, 11.00),
    ("BUY",  "0.02500000", 43000,  8.50),
    ("SELL", "0.01500000", 52000,  6.00),
    ("BUY",  "0.06000000", 58000, 18.00),
    ("BUY",  "0.01000000", 62000,  4.00),
]

BUDGETS_DATA = [
    ("Renta",          1200),
    ("Comida",          350),
    ("Transporte",      200),
    ("Entretenimiento", 150),
    ("Salud",           300),
    ("Ropa",            150),
    ("Restaurantes",    200),
    ("Servicios",       200),
    ("Educación",       300),
    ("Gimnasio",        100),
]

# Transacciones recurrentes: (nombre, tipo, monto, categoría, frecuencia, día_del_mes)
RECURRING_DATA = [
    ("Salario mensual",     "income",  3500, "Salario",         "monthly",   1),
    ("Renta departamento",  "expense", 1200, "Renta",           "monthly",   5),
    ("Netflix",             "expense",   18, "Entretenimiento", "monthly",  10),
    ("Spotify",             "expense",   10, "Entretenimiento", "monthly",  10),
    ("Internet y teléfono", "expense",   80, "Servicios",       "monthly",  15),
    ("Gym mensual",         "expense",   65, "Gimnasio",        "monthly",   1),
    ("Seguro médico",       "expense",  200, "Salud",           "monthly",   3),
    ("Freelance semanal",   "income",   200, "Freelance",       "weekly",    1),
    ("Supermercado",        "expense",  280, "Comida",          "biweekly",  7),
]


class Command(BaseCommand):
    help = "Carga datos de demostración para un usuario"

    def add_arguments(self, parser):
        parser.add_argument("--username", type=str, default="demo", help="Username del usuario destino")
        parser.add_argument("--clear",    action="store_true",       help="Borrar datos existentes antes de cargar")

    def handle(self, *args, **options):
        username = options["username"]

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            user = User.objects.create_user(
                username=username,
                email="demo@financeapp.local",
                password="demo1234",
            )
            self.stdout.write(f"  Usuario '{username}' creado (contraseña: demo1234)")

        if options["clear"]:
            self._clear_data(user)
            self.stdout.write("  Datos anteriores eliminados.")

        self._load_income(user)
        self._load_expenses(user)
        self._load_goals(user)
        self._load_btc(user)
        self._load_budgets(user)
        self._load_recurring(user)

        self.stdout.write(self.style.SUCCESS(
            f"\n✓ Datos demo cargados para '{username}'. "
            f"Login: username='{username}' / password='demo1234'."
        ))

    def _clear_data(self, user):
        from income.models import Income
        from expenses.models import Expense
        from goals.models import Goal
        from investments.models import BitcoinTransaction
        from budgets.models import Budget
        from recurring.models import RecurringTransaction
        Income.objects.filter(user=user).delete()
        Expense.objects.filter(user=user).delete()
        Goal.objects.filter(user=user).delete()
        BitcoinTransaction.objects.filter(user=user).delete()
        Budget.objects.filter(user=user).delete()
        RecurringTransaction.objects.filter(user=user).delete()

    def _random_date(self, months_back=6, min_days_ago=1):
        """Fecha aleatoria en los últimos N meses, al menos min_days_ago antes de hoy."""
        end   = date.today() - timedelta(days=min_days_ago)
        start = date.today() - timedelta(days=months_back * 30)
        if start >= end:
            return end
        delta = (end - start).days
        return start + timedelta(days=random.randint(0, delta))

    def _load_income(self, user):
        from income.models import Income
        created = 0
        for category, amount, desc in INCOME_DATA:
            Income.objects.create(
                user=user,
                category=category,
                amount=Decimal(str(amount + random.randint(-30, 30))),
                description=desc,
                date=self._random_date(months_back=6),
            )
            created += 1
        self.stdout.write(f"  ✓ {created} ingresos creados")

    def _load_expenses(self, user):
        from expenses.models import Expense
        created = 0
        for category, amount, desc in EXPENSE_DATA:
            Expense.objects.create(
                user=user,
                category=category,
                amount=Decimal(str(amount + random.randint(-15, 15))),
                description=desc,
                date=self._random_date(months_back=6),
            )
            created += 1
        self.stdout.write(f"  ✓ {created} gastos creados")

    def _load_goals(self, user):
        from goals.models import Goal
        created = 0
        for title, target, current in GOALS_DATA:
            g = Goal.objects.create(
                user=user,
                title=title,
                target_amount=Decimal(str(target)),
                current_amount=Decimal(str(current)),
            )
            if g.current_amount >= g.target_amount:
                g.is_completed = True
                g.save(update_fields=["is_completed"])
            created += 1
        self.stdout.write(f"  ✓ {created} metas creadas")

    def _load_btc(self, user):
        from investments.models import BitcoinTransaction
        created = 0
        # Fechas espaciadas en los últimos 18 meses
        base_date = date.today() - timedelta(days=540)
        spacing   = 540 // len(BTC_DATA)

        for i, (tx_type, btc_qty, price, commission) in enumerate(BTC_DATA):
            tx_date  = base_date + timedelta(days=i * spacing + random.randint(0, 15))
            btc_amount = Decimal(btc_qty)
            usd_amount = (btc_amount * Decimal(str(price))).quantize(Decimal("0.01"))
            BitcoinTransaction.objects.create(
                user=user,
                transaction_type=tx_type,
                btc_amount=btc_amount,
                usd_amount=usd_amount,
                btc_price_at_transaction=Decimal(str(price)),
                commission_usd=Decimal(str(commission)),
                date=tx_date,
            )
            created += 1
        self.stdout.write(f"  ✓ {created} transacciones BTC creadas")

    def _load_budgets(self, user):
        from budgets.models import Budget
        today   = date.today()
        created = 0
        for category, amount in BUDGETS_DATA:
            Budget.objects.get_or_create(
                user=user,
                category=category,
                month=today.month,
                year=today.year,
                defaults={"amount": Decimal(str(amount))},
            )
            created += 1
        self.stdout.write(f"  ✓ {created} presupuestos creados")

    def _load_recurring(self, user):
        from recurring.models import RecurringTransaction
        created = 0
        for name, rtype, amount, category, frequency, day in RECURRING_DATA:
            RecurringTransaction.objects.get_or_create(
                user=user,
                name=name,
                defaults={
                    "type":         rtype,
                    "amount":       Decimal(str(amount)),
                    "category":     category,
                    "frequency":    frequency,
                    "day_of_month": day,
                    "start_date":   date.today().replace(day=1),
                    "is_active":    True,
                }
            )
            created += 1
        self.stdout.write(f"  ✓ {created} transacciones recurrentes creadas")

"""
Comando para cargar datos de demostración en una cuenta de usuario.

Uso:
    python3 manage.py load_demo_data --username demo
    python3 manage.py load_demo_data --username demo --clear
"""
import random
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model

User = get_user_model()

INCOME_DATA = [
    ("Salario",          3500),
    ("Salario",          3500),
    ("Salario",          3500),
    ("Freelance",         800),
    ("Freelance",         600),
    ("Inversiones",       150),
    ("Bonificación",      400),
]

EXPENSE_DATA = [
    ("Renta",            1200),
    ("Comida",            320),
    ("Comida",            280),
    ("Comida",            310),
    ("Transporte",        180),
    ("Transporte",        160),
    ("Entretenimiento",   120),
    ("Entretenimiento",    90),
    ("Salud",             200),
    ("Ropa",              150),
    ("Servicios",          80),
    ("Servicios",          60),
    ("Educación",         250),
    ("Restaurantes",      180),
]

GOALS_DATA = [
    ("Fondo de emergencia", 10000, 6500),
    ("Vacaciones Europa",    3000,  900),
    ("Laptop nueva",         1500, 1500),
    ("Auto",                20000, 3200),
]

BTC_DATA = [
    ("buy",  "0.05", 28000),
    ("buy",  "0.03", 35000),
    ("sell", "0.02", 42000),
    ("buy",  "0.04", 38000),
]

BUDGETS_DATA = [
    ("Comida",           350),
    ("Transporte",       200),
    ("Entretenimiento",  150),
    ("Salud",            250),
    ("Ropa",             100),
    ("Restaurantes",     200),
]


