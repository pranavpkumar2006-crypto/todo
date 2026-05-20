# Generated for the Daily Routine planner.
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Quote",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("text", models.CharField(max_length=280)),
                ("author", models.CharField(blank=True, max_length=80)),
                ("active", models.BooleanField(default=True)),
            ],
            options={"ordering": ["text"]},
        ),
        migrations.CreateModel(
            name="RoutineCategory",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "slug",
                    models.SlugField(
                        choices=[
                            ("morning", "Morning Routine"),
                            ("afternoon", "Afternoon Tasks"),
                            ("evening", "Evening Tasks"),
                            ("night", "Night Routine"),
                        ],
                        max_length=30,
                        unique=True,
                    ),
                ),
                ("name", models.CharField(max_length=80)),
                ("icon", models.CharField(blank=True, max_length=8)),
                ("sort_order", models.PositiveSmallIntegerField(default=0)),
            ],
            options={"verbose_name_plural": "routine categories", "ordering": ["sort_order", "name"]},
        ),
        migrations.CreateModel(
            name="DailyProgress",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("date", models.DateField(default=django.utils.timezone.localdate)),
                ("completed_tasks", models.PositiveIntegerField(default=0)),
                ("total_tasks", models.PositiveIntegerField(default=0)),
                ("streak_count", models.PositiveIntegerField(default=0)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "user",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="daily_progress", to=settings.AUTH_USER_MODEL),
                ),
            ],
            options={"ordering": ["-date"], "unique_together": {("user", "date")}},
        ),
        migrations.CreateModel(
            name="Task",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=180)),
                ("completed", models.BooleanField(default=False)),
                ("routine_date", models.DateField(default=django.utils.timezone.localdate)),
                ("saved_to_routine", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "category",
                    models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="tasks", to="planner.routinecategory"),
                ),
                (
                    "user",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="tasks", to=settings.AUTH_USER_MODEL),
                ),
            ],
            options={
                "ordering": ["completed", "-created_at"],
                "indexes": [
                    models.Index(fields=["user", "routine_date", "completed"], name="planner_tas_user_id_e34ec7_idx"),
                    models.Index(fields=["category", "routine_date"], name="planner_tas_categor_c70715_idx"),
                ],
            },
        ),
    ]
