from django.contrib.auth.views import LogoutView
from django.urls import path

from apps.accounts.recovery import forgot, reset
from apps.accounts.views import access, password
from apps.ai_coach.views import chat
from apps.dashboard.profile import measurements, profile
from apps.dashboard.views import (
    context,
    edit_session,
    health,
    home,
    landing,
    overview,
    preview,
    progress,
    remove_measurement,
)
from apps.nutrition.views import intake, nutrition
from apps.workouts.views import workouts

urlpatterns = [
    path("api/me/workouts/", workouts),
    path("api/me/workouts/<str:key>/", workouts),
    path("api/me/nutrition/", nutrition),
    path("api/me/nutrition/<str:key>/", nutrition),
    path("api/me/water/", intake),
    *[
        path(f"api/me/water/{action}/", intake, {"action": action})
        for action in ("increment", "decrement", "reset")
    ],
    path("api/me/profile/", profile),
    path("api/me/measurements/", measurements),
    path("api/me/measurements/<str:key>/", measurements),
    path("forgot/", forgot),
    path("reset/<int:uid>/<slug:token>/", reset),
    path("password/", password),
    path("workouts/<str:key>/", edit_session),
    path("measurements/<str:key>/delete/", remove_measurement),
    path("api/me/progress/", progress),
    path("", landing),
    path("health/", health),
    path("api/me/dashboard/", overview),
    path("ai/api/chat/", chat),
    path("ai/", home, {"page": "AI Coach"}),
    path("login/", access),
    path("signup/", access, {"signup": True}),
    path("logout/", LogoutView.as_view(next_page="/login/")),
    path("api/me/preview/", preview),
    path("api/me/context/", context),
    *[
        path(name.lower() + "/", home, {"page": name})
        for name in (
            "Profile",
            "Workouts",
            "Nutrition",
            "Progress",
            "Water",
            "Settings",
        )
    ],
]
