"""
Tests para core/importers.py
Cubre: formato correcto, errores de validación, aislamiento por usuario.
"""
import io
from decimal import Decimal
from datetime import date
from django.test import TestCase
from django.contrib.auth import get_user_model

from core.importers import import_transactions_from_csv
from income.models import Income
from expenses.models import Expense

User = get_user_model()


def _csv(content: str):
    """Retorna un objeto tipo file con el contenido del CSV."""
    return io.BytesIO(content.encode("utf-8"))


class CSVImportBasicTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="csv_user", password="pass")

    def test_import_income(self):
        f = _csv("tipo,monto,categoria,descripcion,fecha\nincome,1500.00,Salario,Sueldo,2025-01-15\n")
        result = import_transactions_from_csv(f, self.user)
        self.assertEqual(result["created"], 1)
        self.assertEqual(Income.objects.filter(user=self.user).count(), 1)
        inc = Income.objects.get(user=self.user)
        self.assertEqual(inc.amount,   Decimal("1500.00"))
        self.assertEqual(inc.category, "Salario")
        self.assertEqual(inc.date,     date(2025, 1, 15))

    def test_import_expense(self):
        f = _csv("tipo,monto,categoria,descripcion,fecha\nexpense,320.50,Comida,Super,2025-01-20\n")
        result = import_transactions_from_csv(f, self.user)
        self.assertEqual(result["created"], 1)
        self.assertEqual(Expense.objects.filter(user=self.user).count(), 1)

    def test_import_spanish_keywords(self):
        f = _csv("tipo,monto,categoria,descripcion,fecha\ningreso,500,Freelance,,2025-02-01\ngasto,200,Renta,,2025-02-05\n")
        result = import_transactions_from_csv(f, self.user)
        self.assertEqual(result["created"], 2)

    def test_import_multiple_rows(self):
        rows = "tipo,monto,categoria,descripcion,fecha\n"
        for i in range(10):
            rows += f"income,{100+i},Cat{i},Desc,2025-0{(i%9)+1}-01\n"
        result = import_transactions_from_csv(_csv(rows), self.user)
        self.assertEqual(result["created"], 10)
        self.assertEqual(result["errors"], [])


class CSVImportValidationTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="csv_val_user", password="pass")

    def test_invalid_type(self):
        f = _csv("tipo,monto,categoria,descripcion,fecha\nxxx,100,Cat,,2025-01-01\n")
        result = import_transactions_from_csv(f, self.user)
        self.assertEqual(result["created"], 0)
        self.assertEqual(result["skipped"], 1)
        self.assertEqual(len(result["errors"]), 1)

    def test_invalid_amount(self):
        f = _csv("tipo,monto,categoria,descripcion,fecha\nincome,abc,Cat,,2025-01-01\n")
        result = import_transactions_from_csv(f, self.user)
        self.assertEqual(result["created"], 0)
        self.assertGreater(len(result["errors"]), 0)

    def test_negative_amount(self):
        f = _csv("tipo,monto,categoria,descripcion,fecha\nincome,-100,Cat,,2025-01-01\n")
        result = import_transactions_from_csv(f, self.user)
        self.assertEqual(result["created"], 0)

    def test_invalid_date(self):
        f = _csv("tipo,monto,categoria,descripcion,fecha\nincome,100,Cat,,not-a-date\n")
        result = import_transactions_from_csv(f, self.user)
        self.assertEqual(result["created"], 0)

    def test_future_date_rejected(self):
        f = _csv(f"tipo,monto,categoria,descripcion,fecha\nincome,100,Cat,,2099-01-01\n")
        result = import_transactions_from_csv(f, self.user)
        self.assertEqual(result["created"], 0)

    def test_partial_success(self):
        f = _csv("tipo,monto,categoria,descripcion,fecha\n"
                 "income,500,Salario,,2025-01-01\n"
                 "xxx,100,Cat,,2025-01-02\n"
                 "expense,200,Comida,,2025-01-03\n")
        result = import_transactions_from_csv(f, self.user)
        self.assertEqual(result["created"], 2)
        self.assertEqual(result["skipped"], 1)

    def test_empty_file(self):
        result = import_transactions_from_csv(_csv(""), self.user)
        self.assertEqual(result["created"], 0)
        self.assertGreater(len(result["errors"]), 0)

    def test_amounts_with_commas(self):
        f = _csv("tipo,monto,categoria,descripcion,fecha\nincome,\"1,500.00\",Salario,,2025-01-01\n")
        result = import_transactions_from_csv(f, self.user)
        self.assertEqual(result["created"], 1)

    def test_isolation_between_users(self):
        other = User.objects.create_user(username="other_csv", password="pass")
        f = _csv("tipo,monto,categoria,descripcion,fecha\nincome,999,Cat,,2025-01-01\n")
        import_transactions_from_csv(f, other)
        self.assertEqual(Income.objects.filter(user=self.user).count(), 0)
