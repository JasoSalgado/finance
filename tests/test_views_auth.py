"""
Tests de vistas y autenticación.
Cubre: login/logout, registro, acceso sin autenticar, redirects.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

User = get_user_model()


class AuthViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username="test_auth", password="securepass123", email="test@example.com"
        )

    def test_login_page_loads(self):
        resp = self.client.get(reverse("users:login"))
        self.assertEqual(resp.status_code, 200)

    def test_register_page_loads(self):
        resp = self.client.get(reverse("users:register"))
        self.assertEqual(resp.status_code, 200)

    def test_login_valid_credentials(self):
        resp = self.client.post(reverse("users:login"), {
            "username": "test_auth", "password": "securepass123"
        })
        self.assertRedirects(resp, reverse("dashboard:overview"), fetch_redirect_response=False)

    def test_login_invalid_credentials(self):
        resp = self.client.post(reverse("users:login"), {
            "username": "test_auth", "password": "wrongpassword"
        })
        self.assertEqual(resp.status_code, 200)

    def test_dashboard_requires_login(self):
        resp = self.client.get(reverse("dashboard:overview"))
        self.assertRedirects(resp, f"/users/login/?next=/", fetch_redirect_response=False)

    def test_logout_redirects(self):
        self.client.login(username="test_auth", password="securepass123")
        resp = self.client.post(reverse("users:logout"))
        self.assertIn(resp.status_code, [200, 302])

    def test_authenticated_user_sees_dashboard(self):
        self.client.login(username="test_auth", password="securepass123")
        resp = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(resp.status_code, 200)

    def test_register_creates_user(self):
        resp = self.client.post(reverse("users:register"), {
            "username":  "newuser",
            "email":     "new@example.com",
            "password1": "complexpass456!",
            "password2": "complexpass456!",
        })
        self.assertTrue(User.objects.filter(username="newuser").exists())

    def test_protected_views_redirect_unauthenticated(self):
        protected = [
            reverse("income:list"),
            reverse("expenses:list"),
            reverse("goals:list"),
            reverse("budgets:list"),
            reverse("recurring:list"),
        ]
        for url in protected:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302,
                             msg=f"URL {url} debería redirigir a login")


class IncomeExpenseViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="ie_user", password="pass")
        self.client.login(username="ie_user", password="pass")

    def test_income_list_loads(self):
        resp = self.client.get(reverse("income:list"))
        self.assertEqual(resp.status_code, 200)

    def test_expense_list_loads(self):
        resp = self.client.get(reverse("expenses:list"))
        self.assertEqual(resp.status_code, 200)

    def test_budgets_list_loads(self):
        resp = self.client.get(reverse("budgets:list"))
        self.assertEqual(resp.status_code, 200)

    def test_recurring_list_loads(self):
        resp = self.client.get(reverse("recurring:list"))
        self.assertEqual(resp.status_code, 200)

    def test_import_csv_get_loads(self):
        resp = self.client.get(reverse("core:import_csv"))
        self.assertEqual(resp.status_code, 200)
