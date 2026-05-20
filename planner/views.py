import json
import random
from datetime import timedelta

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from .models import DailyProgress, Quote, RoutineCategory, Task


DEFAULT_CATEGORIES = [
    ("morning", "Morning Routine", "🌅", 1),
    ("afternoon", "Afternoon Tasks", "☀", 2),
    ("evening", "Evening Tasks", "🌇", 3),
    ("night", "Night Routine", "🌙", 4),
]

DEFAULT_QUOTES = [
    ("Success is the sum of small efforts repeated daily.", "Robert Collier"),
    ("Discipline is the bridge between goals and achievement.", "Jim Rohn"),
    ("Do it now. Sometimes later becomes never.", ""),
    ("Small steps every day become remarkable progress.", ""),
    ("Your future is built by what you repeat today.", ""),
]

SUGGESTED_TASKS = {
    "morning": ["Drink water and stretch", "Review today’s top 3 priorities", "Take a 10 minute walk"],
    "afternoon": ["Clear one important work block", "Tidy inbox for 10 minutes", "Plan a healthy lunch break"],
    "evening": ["Review completed tasks", "Prepare tomorrow’s first task", "Spend 20 minutes learning"],
    "night": ["Set out essentials for tomorrow", "Journal one win from today", "Screen-free wind down"],
}


def ensure_seed_data():
    for slug, name, icon, order in DEFAULT_CATEGORIES:
        RoutineCategory.objects.get_or_create(
            slug=slug,
            defaults={"name": name, "icon": icon, "sort_order": order},
        )
    for text, author in DEFAULT_QUOTES:
        Quote.objects.get_or_create(text=text, defaults={"author": author})


def task_payload(task):
    return {
        "id": task.id,
        "title": task.title,
        "completed": task.completed,
        "category": task.category.slug,
        "categoryName": task.category.name,
        "date": task.routine_date.isoformat(),
    }


def progress_payload(user):
    today = timezone.localdate()
    qs = Task.objects.filter(user=user, routine_date=today)
    total = qs.count()
    completed = qs.filter(completed=True).count()
    percent = round((completed / total) * 100) if total else 0
    streak = calculate_streak(user)
    DailyProgress.objects.update_or_create(
        user=user,
        date=today,
        defaults={"total_tasks": total, "completed_tasks": completed, "streak_count": streak},
    )
    return {
        "total": total,
        "completed": completed,
        "pending": total - completed,
        "percent": percent,
        "score": percent,
        "streak": streak,
    }


def calculate_streak(user):
    today = timezone.localdate()
    streak = 0
    for offset in range(0, 365):
        day = today - timedelta(days=offset)
        day_tasks = Task.objects.filter(user=user, routine_date=day)
        total = day_tasks.count()
        if total and day_tasks.filter(completed=True).count() == total:
            streak += 1
            continue
        if offset == 0 and total == 0:
            continue
        break
    return streak


def pick_quote():
    quote = Quote.objects.filter(active=True).order_by("?").first()
    if quote:
        return {"text": quote.text, "author": quote.author}
    text, author = random.choice(DEFAULT_QUOTES)
    return {"text": text, "author": author}


@login_required
def dashboard(request):
    ensure_seed_data()
    today = timezone.localdate()
    categories = list(RoutineCategory.objects.all())
    tasks_by_category = {category.slug: [] for category in categories}
    tasks = Task.objects.filter(user=request.user, routine_date=today).select_related("category")
    for task in tasks:
        tasks_by_category[task.category.slug].append(task)

    counts = tasks.aggregate(
        total=Count("id"),
        completed=Count("id", filter=Q(completed=True)),
    )
    progress = progress_payload(request.user)
    return render(
        request,
        "planner/dashboard.html",
        {
            "categories": categories,
            "tasks_by_category": tasks_by_category,
            "tasks_data": [task_payload(task) for task in tasks],
            "progress": progress,
            "quote": pick_quote(),
            "today": today,
            "counts": counts,
        },
    )


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("dashboard")
    return render(request, "planner/register.html", {"form": form})


@login_required
@require_http_methods(["GET", "POST"])
def task_collection(request):
    ensure_seed_data()
    today = timezone.localdate()
    if request.method == "GET":
        tasks = Task.objects.filter(user=request.user, routine_date=today).select_related("category")
        return JsonResponse({"tasks": [task_payload(task) for task in tasks], "progress": progress_payload(request.user)})

    data = json.loads(request.body or "{}")
    title = (data.get("title") or "").strip()
    category_slug = data.get("category") or "morning"
    if not title:
        return JsonResponse({"error": "Task title is required."}, status=400)
    category = get_object_or_404(RoutineCategory, slug=category_slug)
    task = Task.objects.create(user=request.user, category=category, title=title, routine_date=today)
    return JsonResponse({"task": task_payload(task), "progress": progress_payload(request.user)}, status=201)


@login_required
@require_http_methods(["PATCH", "DELETE"])
def task_detail(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    if request.method == "DELETE":
        task.delete()
        return JsonResponse({"deleted": task_id, "progress": progress_payload(request.user)})

    data = json.loads(request.body or "{}")
    title = (data.get("title") or "").strip()
    if not title:
        return JsonResponse({"error": "Task title is required."}, status=400)
    task.title = title
    if "category" in data:
        task.category = get_object_or_404(RoutineCategory, slug=data["category"])
    task.save(update_fields=["title", "category", "updated_at"])
    return JsonResponse({"task": task_payload(task), "progress": progress_payload(request.user)})


@login_required
@require_POST
def toggle_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    task.completed = not task.completed
    task.save(update_fields=["completed", "updated_at"])
    return JsonResponse({"task": task_payload(task), "progress": progress_payload(request.user)})


@login_required
@require_POST
def reset_day(request):
    Task.objects.filter(user=request.user, routine_date=timezone.localdate()).delete()
    return JsonResponse({"ok": True, "progress": progress_payload(request.user)})


@login_required
@require_POST
def save_routine(request):
    updated = Task.objects.filter(user=request.user, routine_date=timezone.localdate()).update(saved_to_routine=True)
    return JsonResponse({"ok": True, "saved": updated, "progress": progress_payload(request.user)})


@login_required
def random_quote(request):
    ensure_seed_data()
    return JsonResponse({"quote": pick_quote()})


@login_required
def suggestions(request):
    ensure_seed_data()
    existing = set(
        Task.objects.filter(user=request.user, routine_date=timezone.localdate()).values_list("title", flat=True)
    )
    ideas = []
    for category, titles in SUGGESTED_TASKS.items():
        for title in titles:
            if title not in existing:
                ideas.append({"title": title, "category": category})
    return JsonResponse({"suggestions": ideas[:8]})
