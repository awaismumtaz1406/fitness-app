from django.urls import path
from django.contrib.auth.views import LogoutView
from apps.accounts.views import access
from apps.dashboard.views import home, context, preview

urlpatterns = [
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
