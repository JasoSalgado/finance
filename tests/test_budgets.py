"""
Tests para la app budgets.
Cubre: modelo, cálculo de gasto vs presupuesto, estados.
"""
from decimal import Decimal
from datetime import date
from django.test import TestCase
from django.contrib.auth import get_user_model

from budgets.models import Budget
from budgets.services import get_budgets_with_spending

from expenses.models import Expense

User = get_user_model()


class BudgetModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="budget_user", password="pass")

    def test_create_budget(self):
        b = Budget.objects.create(
            user=self.user, category="Comida",
            amount=Decimal("500"), month=1, year=2025,
        )
        self.assertEqual(str(b.category), "Comida")
        self.assertEqual(b.amount, Decimal("500"))

    def test_unique_constraint(self):
        from django.db import IntegrityError
        Budget.objects.create(user=self.user, category="Renta", amount=Decimal("1200"), month=3, year=2025)
        with self.assertRaises(IntegrityError):
            Budget.objects.create(user=self.user, category="Renta", amount=Decimal("1300"), month=3, year=2025)


class BudgetSpendingTest(TestCase):
    def setUp(self):
        self.user  = User.objects.create_user(username="bspend_user", password="pass")
        self.month = 6
        self.year  = 2025
        Budget.objects.create(
            user=self.user, category="Comida",
            amount=Decimal("500"), month=self.month, year=self.year,
        )

    def _add_expense(self, amount, day=1):
        Expense.objects.create(
            user=self.user, amount=Decimal(str(amount)),
            category="Comida",
            date=date(self.year, self.month, day),
        )

    def test_no_spending(self):
        result = get_budgets_with_spending(self.user, self.month, self.year)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["spent"], Decimal("0"))
        self.assertEqual(result[0]["status"], "ok")

    def test_partial_spending(self):
        self._add_expense(200)
        result = get_budgets_with_spending(self.user, self.month, self.year)
        self.assertEqual(result[0]["spent"],     Decimal("200"))
        self.assertEqual(result[0]["remaining"], Decimal("300"))
        self.assertEqual(result[0]["status"],    "ok")

    def test_warning_threshold(self):
        self._add_expense(410)   # 82% → warning
        result = get_budgets_with_spending(self.user, self.month, self.year)
        self.assertEqual(result[0]["status"], "warning")

    def test_danger_threshold(self):
        self._add_expense(600)   # 120% → danger
        result = get_budgets_with_spending(self.user, self.month, self.year)
        self.assertEqual(result[0]["status"],    "danger")
        self.assertLess(result[0]["remaining"],  Decimal("0"))

    def test_spending_isolated_to_month(self):
        # Gasto en mes diferente no debe contar
        Expense.objects.create(
            user=self.user, amount=Decimal("300"), category="Comida",
            date=date(self.year, self.month + 1, 1),
        )
        result = get_budgets_with_spending(self.user, self.month, self.year)
        self.assertEqual(result[0]["spent"], Decimal("0"))

    def test_spending_isolated_to_user(self):
        other = User.objects.create_user(username="other_budget", password="pass")
        Expense.objects.create(user=other, amount=Decimal("400"), category="Comida",
                               date=date(self.year, self.month, 1))
        result = get_budgets_with_spending(self.user, self.month, self.year)
        self.assertEqual(result[0]["spent"], Decimal("0"))

    def test_ordering_critical_first(self):
        Budget.objects.create(user=self.user, category="Transporte",
                              amount=Decimal("200"), month=self.month, year=self.year)
        # Gastar 110% en Comida
        self._add_expense(550)
        result = get_budgets_with_spending(self.user, self.month, self.year)
        self.assertEqual(result[0]["status"], "danger")
