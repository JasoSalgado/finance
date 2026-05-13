from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("investments", "0002_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="bitcointransaction",
            name="date",
            field=models.DateField(db_index=True),
        ),
        migrations.AlterField(
            model_name="bitcointransaction",
            name="transaction_type",
            field=models.CharField(choices=[("BUY", "Compra"), ("SELL", "Venta")], db_index=True, max_length=4),
        ),
    ]
