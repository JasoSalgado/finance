from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("expenses", "0002_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="expense",
            name="date",
            field=models.DateField(db_index=True),
        ),
        migrations.AlterField(
            model_name="expense",
            name="category",
            field=models.CharField(db_index=True, max_length=100),
        ),
    ]
