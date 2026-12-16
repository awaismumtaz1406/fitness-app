from datetime import timedelta

from bson import ObjectId
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.forms import formset_factory
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.ai_coach.services.ai_context_builder import build_context
from apps.ai_coach.views import unavailable
from apps.nutrition.forms import Meal, types
from apps.nutrition.meals import meals
from apps.nutrition.services import meals_page
from apps.workouts.services import session_data, stats, workout_page
from apps.workouts.tracker import Entry, Session, Workout, categories, library, record

from .common import Filters, filters
from .metrics import Metrics, restore, save, targets
from .models import Snapshot
from .services import analytics, daily, dashboard, today_summary


@api_view(["GET"])
def context(request):
    return Response(build_context(request.user.pk))


Entries = formset_factory(
    Entry, min_num=1, validate_min=True, max_num=20, validate_max=True, extra=0
)


@login_required
def home(request, page="Overview"):
    uid = request.user.pk
    p = targets(uid)
    data = request.POST if request.method == "POST" else None
    form = Metrics(data if page == "Profile" else None, initial=p)
    error = None
    session = Session(data if page == "Workouts" else None)
    entries = Entries(data if page == "Workouts" else None)
    query = Filters(request.GET)
    if not query.is_valid():
        return HttpResponseBadRequest(
            "Invalid dates, filter or page. Go back and check your selection."
        )
    params = query.cleaned_data
    if data is not None:
        if page == "Profile":
            if form.is_valid():
                save(uid, form.cleaned_data)
                return redirect("/")
        elif page == "Workouts":
            if session.is_valid() and entries.is_valid():
                record(uid, session.cleaned_data, entries.cleaned_data)
                messages.success(request, "Workout saved.")
                return redirect("/workouts/")
            error = "Check all exercise fields, duration and set limits."
        elif page == "Nutrition" and p and data.get("meal") in ("0", "1", "2", "3"):
            meals(uid, p, int(data["meal"]))
            return redirect("/nutrition/")
        else:
            return HttpResponseBadRequest()
    info = dict(page=page, p=p, form=form, error=error)
    info.update(coach_status=unavailable(), params=params)
    today = timezone.localdate()
    if page in ("Overview", "Nutrition", "Water"):
        info.update(today=today_summary(uid, p))
    if page == "Overview":
        info.update(stats(uid, []))
        info["weights"] = list(
            Snapshot.objects(user_id=uid)
            .only("weight_kg")
            .order_by("-recorded_at")
            .limit(30)
            .scalar("weight_kg")
        )
    if page == "Workouts":
        logs = workout_page(uid, params)
        info.update(stats(uid, logs["results"]))
        info.update(
            library=library(uid),
            entries=entries,
            session=session,
            logs=logs,
            choices=categories,
        )
    if page == "Profile":
        info["measurements"] = Paginator(
            Snapshot.objects(user_id=uid).order_by("-recorded_at", "-id"), 15
        ).get_page(params["page"])
    if page == "Nutrition":
        info.update(meals(uid, p))
        week = daily(uid, today - timedelta(days=6), today)
        info.update(
            logs=meals_page(uid, params),
            mealform=Meal(),
            choices=types,
            week=week,
            week_kcal=sum(x["calories"] for x in week),
        )
    if page == "Water":
        from apps.nutrition.models import WaterLog

        info["buckets"] = Paginator(
            WaterLog.objects(user_id=uid).order_by("-date"), 30
        ).get_page(params["page"])
    return render(request, "home.html", info)


@api_view(["POST"])
def preview(request):
    from .metrics import calculate

    if not isinstance(request.data, dict):
        return Response(dict(error="Expected fields"), status=400)
    form = Metrics(request.data)
    if not form.is_valid():
        return Response(form.errors, status=400)
    return Response(calculate(form.cleaned_data))


@login_required
def edit_session(request, key):
    uid = request.user.pk
    if not ObjectId.is_valid(key):
        raise Http404
    workout = Workout.objects(user_id=uid, pk=key).first()
    if not workout:
        raise Http404
    data = request.POST if request.method == "POST" else None
    if data and data.get("delete") == "yes":
        workout.delete()
        messages.success(request, "Session deleted. Records and volume updated.")
        return redirect("/workouts/")
    initial = session_data(workout)["exercises"]
    entries = Entries(data, initial=initial if data is None else None)
    form = Session(data, initial=session_data(workout))
    if form.is_valid() and entries.is_valid():
        if not record(uid, form.cleaned_data, entries.cleaned_data, existing=workout):
            raise Http404
        messages.success(request, "Session updated.")
        return redirect("/workouts/")
    return render(
        request,
        "edit.html",
        dict(
            form=form,
            library=library(uid),
            entries=entries,
            title="Edit session",
            back="/workouts/",
        ),
    )


@login_required
@require_POST
def remove_measurement(request, key):
    uid = request.user.pk
    if not ObjectId.is_valid(key) or not Snapshot.objects(user_id=uid, pk=key).delete():
        raise Http404
    restore(uid)
    messages.success(
        request, "Measurement removed. Targets now reflect your latest saved entry."
    )
    return redirect("/profile/")


@api_view(["GET"])
def progress(request):
    uid = request.user.pk
    return Response(analytics(uid, filters(request)))


@api_view(["GET"])
def overview(request):
    return Response(dashboard(request.user.pk))


def landing(request):
    return (
        home(request)
        if request.user.is_authenticated
        else render(request, "landing.html")
    )


def health(request):
    from django.http import JsonResponse
    from mongoengine.connection import get_db
    from pymongo.errors import PyMongoError

    try:
        get_db().command("ping")
    except PyMongoError:
        return JsonResponse({"ok": False}, status=503)
    return JsonResponse({"ok": True})
