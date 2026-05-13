from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import Goal, GoalContribution


@transaction.atomic
def add_contribution(goal: Goal, amount, date, allow_exceed: bool = False):
    """Añade una contribución y actualiza la meta.

    Si `allow_exceed` es False, se lanzará ValidationError al exceder.
    Si `allow_exceed` es True, la contribución se aceitará y la meta quedará con
    current_amount superior al objetivo.
    """
    amount = Decimal(amount)
    if amount <= Decimal("0"):
        raise ValidationError("El monto debe ser positivo.")

    new_current = goal.current_amount + amount
    if new_current > goal.target_amount and not allow_exceed:
        raise ValidationError("La contribución excede el monto objetivo.")

    goal.current_amount = new_current
    if goal.current_amount >= goal.target_amount:
        goal.is_completed = True
    goal.save(update_fields=["current_amount", "is_completed"]) if goal.pk else goal.save()

    return GoalContribution.objects.create(goal=goal, amount=amount, date=date)


def get_goal_progress(goal):
    """Return the completion percentage of a goal as a float between 0.0 and 100.0.

        The operation is:
            1. If target_amount is zero or invalid, return 0.0.
            2. Compute (current_amount / target_amount) * 100.
            3. Return the float, which may exceed 100 if over-contributed.
    """
    try:
        if goal.target_amount and goal.target_amount > 0:
            return float((goal.current_amount / goal.target_amount) * 100)
    except Exception:
        return 0.0
    return 0.0


def get_user_goals_with_progress(user):
    """Return all goals for a user, each annotated with a .progress attribute.

        The operation is:
            1. Query all Goal objects for the user.
            2. For each goal, call get_goal_progress() and attach the result as g.progress.
            3. Return the annotated queryset.
    """
    goals = Goal.objects.filter(user=user)
    for g in goals:
        g.progress = get_goal_progress(g)
    return goals
