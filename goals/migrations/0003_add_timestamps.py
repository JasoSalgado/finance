from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("goals", "0002_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="goal",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, null=True),
        ),
        migrations.AddField(
            model_name="goal",
            name="updated_at",
            field=models.DateTimeField(auto_now=True),
        ),
        migrations.AddField(
            model_name="goalcontribution",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, null=True),
        ),
    ]
