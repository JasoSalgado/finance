"""
Tests para la app recurring.
Cubre: lógica de _should_run, generación de transacciones, aislamiento por usuario.
"""
from decimal import Decimal
from datetime import date
from django.test import TestCase
from django.contrib.auth import get_user_model

from recurring.models import RecurringTransaction
from recurring.services import _should_run, process_recurring_for_user
from income.models import Income
from expenses.models import Expense

User = get_user_model()


def _make_rt(user, type_="expense", frequency="monthly", day=1,
             amount="100", start_date=None, last_run=None, is_active=True):
    return RecurringTransaction(
        user=user,
        name="Test RT",
        type=type_,
        amount=Decimal(amount),
        category="Test",
        frequency=frequency,
        day_of_month=day,
        start_date=start_date or date(2024, 1, 1),
        is_active=is_active,
        last_run=last_run,
    )


class ShouldRunMonthlyTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="rt_user", password="pass")

    def test_runs_on_correct_day(self):
        rt = _make_rt(self.user, day=15)
        self.assertTrue(_should_run(rt, date(2025, 6, 15)))

    def test_does_not_run_on_wrong_day(self):
        rt = _make_rt(self.user, day=15)
        self.assertFalse(_should_run(rt, date(2025, 6, 10)))

    def test_does_not_run_twice_same_month(self):
        rt = _make_rt(self.user, day=15, last_run=date(2025, 6, 15))
        self.assertFalse(_should_run(rt, date(2025, 6, 15)))

    def test_runs_again_next_month(self):
        rt = _make_rt(self.user, day=15, last_run=date(2025, 5, 15))
        self.assertTrue(_should_run(rt, date(2025, 6, 15)))

    def test_inactive_does_not_run(self):
        rt = _make_rt(self.user, day=15, is_active=False)
        self.assertFalse(_should_run(rt, date(2025, 6, 15)))

    def test_before_start_date_does_not_run(self):
        rt = _make_rt(self.user, day=15, start_date=date(2025, 7, 1))
        self.assertFalse(_should_run(rt, date(2025, 6, 15)))

    def test_after_end_date_does_not_run(self):
        rt = _make_rt(self.user, day=15, start_date=date(2024, 1, 1))
        rt.end_date = date(2025, 5, 31)
        self.assertFalse(_should_run(rt, date(2025, 6, 15)))


class ShouldRunWeeklyTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="rt_weekly", password="pass")

    def test_runs_on_7_day_interval(self):
        rt = _make_rt(self.user, frequency="weekly", start_date=date(2025, 6, 2))
        self.assertTrue(_should_run(rt, date(2025, 6, 9)))

    def test_does_not_run_on_wrong_day(self):
        rt = _make_rt(self.user, frequency="weekly", start_date=date(2025, 6, 2))
        self.assertFalse(_should_run(rt, date(2025, 6, 10)))

    def test_does_not_run_twice_in_7_days(self):
        rt = _make_rt(self.user, frequency="weekly", start_date=date(2025, 6, 2),
                      last_run=date(2025, 6, 9))
        self.assertFalse(_should_run(rt, date(2025, 6, 9)))


class ProcessRecurringTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="rt_process", password="pass")

    def test_creates_income(self):
        RecurringTransaction.objects.create(
            user=self.user, name="Sueldo", type="income",
            amount=Decimal("3000"), category="Salario",
            frequency="monthly", day_of_month=1,
            start_date=date(2025, 1, 1),
        )
        target = date(2025, 6, 1)
        count  = process_recurring_for_user(self.user, target)
        self.assertEqual(count, 1)
        self.assertEqual(Income.objects.filter(user=self.user).count(), 1)
        income = Income.objects.get(user=self.user)
        self.assertEqual(income.amount,   Decimal("3000"))
        self.assertEqual(income.category, "Salario")

    def test_creates_expense(self):
        RecurringTransaction.objects.create(
            user=self.user, name="Renta", type="expense",
            amount=Decimal("1200"), category="Renta",
            frequency="monthly", day_of_month=5,
            start_date=date(2025, 1, 1),
        )
        count = process_recurring_for_user(self.user, date(2025, 6, 5))
        self.assertEqual(count, 1)
        self.assertEqual(Expense.objects.filter(user=self.user).count(), 1)

    def test_updates_last_run(self):
        rt = RecurringTransaction.objects.create(
            user=self.user, name="Netflix", type="expense",
            amount=Decimal("15"), category="Suscripciones",
            frequency="monthly", day_of_month=10,
            start_date=date(2025, 1, 1),
        )
        target = date(2025, 6, 10)
        process_recurring_for_user(self.user, target)
        rt.refresh_from_db()
        self.assertEqual(rt.last_run, target)

    def test_does_not_double_generate(self):
        RecurringTransaction.objects.create(
            user=self.user, name="Doble", type="expense",
            amount=Decimal("50"), category="Test",
            frequency="monthly", day_of_month=1,
            start_date=date(2025, 1, 1),
            last_run=date(2025, 6, 1),
        )
        count = process_recurring_for_user(self.user, date(2025, 6, 1))
        self.assertEqual(count, 0)
        self.assertEqual(Expense.objects.filter(user=self.user).count(), 0)

    def test_isolated_per_user(self):
        other = User.objects.create_user(username="other_rt", password="pass")
        RecurringTransaction.objects.create(
            user=other, name="Otro", type="income",
            amount=Decimal("100"), category="X",
            frequency="monthly", day_of_month=1,
            start_date=date(2025, 1, 1),
        )
        count = process_recurring_for_user(self.user, date(2025, 6, 1))
        self.assertEqual(count, 0)
