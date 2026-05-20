from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", auth_views.LoginView.as_view(template_name="planner/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("register/", views.register, name="register"),
    path("api/tasks/", views.task_collection, name="task_collection"),
    path("api/tasks/<int:task_id>/", views.task_detail, name="task_detail"),
    path("api/tasks/<int:task_id>/toggle/", views.toggle_task, name="toggle_task"),
    path("api/reset-day/", views.reset_day, name="reset_day"),
    path("api/save-routine/", views.save_routine, name="save_routine"),
    path("api/quote/", views.random_quote, name="random_quote"),
    path("api/suggestions/", views.suggestions, name="suggestions"),
]
