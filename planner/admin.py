from django.contrib import admin

from .models import DailyProgress, Quote, RoutineCategory, Task


@admin.register(RoutineCategory)
class RoutineCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon", "sort_order")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "category", "routine_date", "completed", "saved_to_routine")
    list_filter = ("completed", "saved_to_routine", "category", "routine_date")
    search_fields = ("title", "user__username")


@admin.register(DailyProgress)
class DailyProgressAdmin(admin.ModelAdmin):
    list_display = ("user", "date", "completed_tasks", "total_tasks", "streak_count")
    list_filter = ("date",)


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ("text", "author", "active")
    list_filter = ("active",)
    search_fields = ("text", "author")
