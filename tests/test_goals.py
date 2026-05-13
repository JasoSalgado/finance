from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from users.models import User
from goals.models import Goal
from goals.services import add_contribution
from django.core.exceptions import ValidationError

class GoalsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="u1", password="pass")
        self.goal = Goal.objects.create(
            user=self.user,
            title="Meta 1",
            target_amount=Decimal("1000.00"),
        )

    def test_goal_completion(self):
        add_contribution(self.goal, Decimal("500.00"), timezone.now().date())
        self.goal.refresh_from_db()
        self.assertFalse(self.goal.is_completed)
        add_contribution(self.goal, Decimal("500.00"), timezone.now().date())
        self.goal.refresh_from_db()
        self.assertTrue(self.goal.is_completed)

    def test_cannot_exceed_target(self):
        with self.assertRaises(ValidationError):
            add_contribution(self.goal, Decimal("1500.00"), timezone.now().date())
