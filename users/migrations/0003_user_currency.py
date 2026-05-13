from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0002_email_verification"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="currency",
            field=models.CharField(
                choices=[
                    ("USD", "USD — Dólar estadounidense"),
                    ("MXN", "MXN — Peso mexicano"),
                    ("EUR", "EUR — Euro"),
                    ("GBP", "GBP — Libra esterlina"),
                    ("CAD", "CAD — Dólar canadiense"),
                    ("ARS", "ARS — Peso argentino"),
                    ("COP", "COP — Peso colombiano"),
                    ("CLP", "CLP — Peso chileno"),
                    ("PEN", "PEN — Sol peruano"),
                    ("BRL", "BRL — Real brasileño"),
                ],
                default="USD",
                max_length=3,
            ),
        ),
    ]
