from django.conf import settings
from django.db import models
from django.utils import timezone


class RoutineCategory(models.Model):
    SLUG_CHOICES = [
        ("morning", "Morning Routine"),
        ("afternoon", "Afternoon Tasks"),
        ("evening", "Evening Tasks"),
        ("night", "Night Routine"),
    ]

    slug = models.SlugField(max_length=30, unique=True, choices=SLUG_CHOICES)
    name = models.CharField(max_length=80)
    icon = models.CharField(max_length=8, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "routine categories"

    def __str__(self):
        return self.name


class Task(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tasks")
    category = models.ForeignKey(RoutineCategory, on_delete=models.PROTECT, related_name="tasks")
    title = models.CharField(max_length=180)
    completed = models.BooleanField(default=False)
    routine_date = models.DateField(default=timezone.localdate)
    saved_to_routine = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["completed", "-created_at"]
        indexes = [
            models.Index(fields=["user", "routine_date", "completed"]),
            models.Index(fields=["category", "routine_date"]),
        ]

    def __str__(self):
        return self.title


class DailyProgress(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="daily_progress")
    date = models.DateField(default=timezone.localdate)
    completed_tasks = models.PositiveIntegerField(default=0)
    total_tasks = models.PositiveIntegerField(default=0)
    streak_count = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "date")
        ordering = ["-date"]

    @property
    def completion_percentage(self):
        if not self.total_tasks:
            return 0
        return round((self.completed_tasks / self.total_tasks) * 100)

    def __str__(self):
        return f"{self.user} - {self.date}"


class Quote(models.Model):
    text = models.CharField(max_length=280)
    author = models.CharField(max_length=80, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["text"]

    def __str__(self):
        return self.text[:80]
