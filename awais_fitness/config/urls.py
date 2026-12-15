from django.urls import path
from django.contrib.auth.views import LogoutView
from apps.accounts.views import access, password
from apps.dashboard.views import (
    home,
    context,
    preview,
    edit_session,
    remove_measurement,
    progress,
)

urlpatterns = [
    path("password/", password),
    path("workouts/<str:key>/", edit_session),
    path("measurements/<str:key>/delete/", remove_measurement),
    path("api/me/progress/", progress),
    path("", home),
    path("login/", access),
    path("signup/", access, {"signup": True}),
    path("logout/", LogoutView.as_view(next_page="/login/")),
    path("api/me/preview/", preview),
    path("api/me/context/", context),
    *[
        path(name.lower() + "/", home, {"page": name})
        for name in ("Profile", "Workouts", "Nutrition")
    ],
]
