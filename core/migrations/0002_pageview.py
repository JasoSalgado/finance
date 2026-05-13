from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="PageView",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("path",        models.CharField(max_length=500)),
                ("view_name",   models.CharField(blank=True, max_length=200)),
                ("method",      models.CharField(default="GET", max_length=10)),
                ("status_code", models.PositiveSmallIntegerField(default=200)),
                ("duration_ms", models.PositiveIntegerField(default=0)),
                ("session_key", models.CharField(blank=True, max_length=40)),
                ("ip_address",  models.GenericIPAddressField(blank=True, null=True)),
                ("user_agent",  models.CharField(blank=True, max_length=300)),
                ("created_at",  models.DateTimeField(auto_now_add=True, db_index=True)),
                ("user", models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="page_views",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="pageview",
            index=models.Index(fields=["user", "created_at"], name="core_pagevi_user_id_idx"),
        ),
        migrations.AddIndex(
            model_name="pageview",
            index=models.Index(fields=["view_name", "created_at"], name="core_pagevi_view_na_idx"),
        ),
        migrations.AddIndex(
            model_name="pageview",
            index=models.Index(fields=["created_at"], name="core_pagevi_created_idx"),
        ),
    ]
