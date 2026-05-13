"""
Tests para dashboard/services.py
Cubre: totales, balance, gráficas, transacciones recientes.
"""
from decimal import Decimal
from datetime import date, timedelta
from django.test import TestCase, RequestFactory
from django.contrib.auth import get_user_model

from income.models import Income
from expenses.models import Expense
from dashboard.services import (
    get_total_income, get_total_expenses,
    get_dashboard_context, _get_recent_transactions,
)

User = get_user_model()


class DashboardTotalsTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="dash_user", password="pass")

    def test_empty_totals(self):
        self.assertEqual(get_total_income(self.user),   Decimal("0.00"))
        self.assertEqual(get_total_expenses(self.user), Decimal("0.00"))

    def test_income_total(self):
        Income.objects.create(user=self.user, amount=Decimal("1000"), category="Salario", date=date.today())
        Income.objects.create(user=self.user, amount=Decimal("500"),  category="Freelance", date=date.today())
        self.assertEqual(get_total_income(self.user), Decimal("1500"))

    def test_expense_total(self):
        Expense.objects.create(user=self.user, amount=Decimal("300"), category="Comida", date=date.today())
        Expense.objects.create(user=self.user, amount=Decimal("200"), category="Renta",  date=date.today())
        self.assertEqual(get_total_expenses(self.user), Decimal("500"))

    def test_balance_positive(self):
        Income.objects.create(user=self.user, amount=Decimal("2000"), category="Salario",  date=date.today())
        Expense.objects.create(user=self.user, amount=Decimal("800"),  category="Varios",   date=date.today())
        ctx = get_dashboard_context(self.user)
        self.assertEqual(ctx["balance"], Decimal("1200.00"))

    def test_balance_negative(self):
        Income.objects.create(user=self.user, amount=Decimal("100"),  category="Otros",   date=date.today())
        Expense.objects.create(user=self.user, amount=Decimal("500"), category="Deudas",  date=date.today())
        ctx = get_dashboard_context(self.user)
        self.assertEqual(ctx["balance"], Decimal("-400.00"))

    def test_totals_isolated_per_user(self):
        other = User.objects.create_user(username="other", password="pass")
        Income.objects.create(user=other, amount=Decimal("9999"), category="X", date=date.today())
        self.assertEqual(get_total_income(self.user), Decimal("0.00"))


class DashboardContextKeysTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="ctx_user", password="pass")

    def test_context_has_required_keys(self):
        ctx = get_dashboard_context(self.user)
        required = [
            "total_income", "total_expenses", "balance",
            "btc_metrics", "goals", "chart_data",
            "budgets_data", "recent_transactions",
        ]
        for key in required:
            self.assertIn(key, ctx, f"Falta clave: {key}")

    def test_chart_data_keys(self):
        ctx = get_dashboard_context(self.user)
        for k in ("bar_labels", "bar_income", "bar_expenses", "donut_labels", "donut_values"):
            self.assertIn(k, ctx["chart_data"])


class RecentTransactionsTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="recent_user", password="pass")
        today = date.today()
        Income.objects.create(user=self.user,  amount=Decimal("500"), category="Salario",  date=today)
        Expense.objects.create(user=self.user, amount=Decimal("200"), category="Comida",   date=today - timedelta(days=1))
        Expense.objects.create(user=self.user, amount=Decimal("100"), category="Transporte", date=today - timedelta(days=2))

    def test_returns_list(self):
        txs = _get_recent_transactions(self.user, limit=10)
        self.assertIsInstance(txs, list)
        self.assertEqual(len(txs), 3)

    def test_ordered_by_date_desc(self):
        txs = _get_recent_transactions(self.user, limit=10)
        dates = [t["date"] for t in txs]
        self.assertEqual(dates, sorted(dates, reverse=True))

    def test_type_field(self):
        txs = _get_recent_transactions(self.user, limit=10)
        types = {t["type"] for t in txs}
        self.assertIn("income",  types)
        self.assertIn("expense", types)

    def test_limit_respected(self):
        for i in range(20):
            Expense.objects.create(user=self.user, amount=Decimal("10"), category="Test",
                                   date=date.today() - timedelta(days=i))
        txs = _get_recent_transactions(self.user, limit=5)
        self.assertLessEqual(len(txs), 5)
