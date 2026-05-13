from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("income", "0002_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="income",
            name="date",
            field=models.DateField(db_index=True),
        ),
        migrations.AlterField(
            model_name="income",
            name="category",
            field=models.CharField(blank=True, db_index=True, max_length=100),
        ),
    ]
