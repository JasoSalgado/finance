from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]

    operations = [
        migrations.CreateModel(
            name="RecurringTransaction",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ("name",         models.CharField(max_length=150)),
                ("type",         models.CharField(choices=[("income","Ingreso"),("expense","Gasto")], max_length=10)),
                ("amount",       models.DecimalField(decimal_places=2, max_digits=14)),
                ("category",     models.CharField(max_length=100)),
                ("frequency",    models.CharField(choices=[("monthly","Mensual"),("biweekly","Quincenal"),("weekly","Semanal")], default="monthly", max_length=20)),
                ("day_of_month", models.PositiveSmallIntegerField(default=1)),
                ("start_date",   models.DateField()),
                ("end_date",     models.DateField(blank=True, null=True)),
                ("is_active",    models.BooleanField(default=True)),
                ("last_run",     models.DateField(blank=True, null=True)),
                ("created_at",   models.DateTimeField(auto_now_add=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="recurring_transactions", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["name"]},
        ),
    ]
