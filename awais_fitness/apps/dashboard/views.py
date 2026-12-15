from django.contrib.auth.decorators import login_required
from django.forms import formset_factory
from django.shortcuts import render, redirect
from django.http import HttpResponseBadRequest
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response
from apps.ai_coach.services.ai_context_builder import build_context
from apps.workouts.tracker import Workout, Entry, Session, record, stats, library
from apps.nutrition.meals import meals
from .metrics import Metrics, save
from .models import Snapshot, Profile


@api_view(["GET"])
def context(request):
    return Response(build_context(request.user.pk))


Entries = formset_factory(
    Entry, min_num=1, validate_min=True, max_num=20, validate_max=True, extra=0
)


@login_required
def home(request, page="Overview"):
    uid = request.user.pk
    obj = Profile.objects(user_id=uid).first()
    p = obj.targets if obj else {}
    data = request.POST if request.method == "POST" else None
    form = Metrics(data if page == "Profile" else None, initial=p)
    error = None
    if data is not None:
        if page == "Profile":
            if form.is_valid():
                save(uid, form.cleaned_data)
                return redirect("/")
        elif page == "Workouts":
            session = Session(data)
            entries = Entries(data)
            if session.is_valid() and entries.is_valid():
                record(uid, session.cleaned_data, entries.cleaned_data)
                return redirect("/workouts/")
            error = "Check all exercise fields, duration and set limits."
        elif page == "Nutrition" and p and data.get("meal") in ("0", "1", "2", "3"):
            meals(uid, p, int(data["meal"]))
            return redirect("/nutrition/")
        else:
            return HttpResponseBadRequest()
    info = dict(page=page, p=p, form=form, error=error)
    if page in ("Overview", "Workouts"):
        info.update(stats(uid))
        info["library"] = library(uid)
        info["weights"] = [
            [timezone.localtime(s.recorded_at).strftime("%d %b"), s.weight_kg]
            for s in Snapshot.objects(user_id=uid).order_by("recorded_at", "id")
        ]
    if page == "Profile":
        info["measurements"] = Snapshot.objects(user_id=uid).order_by(
            "-recorded_at", "-id"
        )
    if page == "Nutrition":
        info.update(meals(uid, p))
    return render(request, "home.html", info)


@api_view(["POST"])
def preview(request):
    from .metrics import calculate

    form = Metrics(request.data)
    if not form.is_valid():
        return Response(form.errors, status=400)
    return Response(calculate(form.cleaned_data))


from bson import ObjectId
from django.http import Http404
from django.views.decorators.http import require_POST
from django.contrib import messages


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
    initial = [
        dict(
            group=e["muscle_group"],
            exercise=e["name"],
            sets=len(e["sets"]),
            **e["sets"][0]
        )
        for e in workout.exercises
    ]
    entries = Entries(data, initial=initial)
    form = Session(
        data, initial=dict(duration_mins=workout.duration_mins, notes=workout.notes)
    )
    if form.is_valid() and entries.is_valid():
        if not record(uid, form.cleaned_data, entries.cleaned_data, existing=workout):
            raise Http404
        messages.success(request, "Session updated.")
        return redirect("/workouts/")
    return render(
        request,
        "edit.html",
        dict(form=form, entries=entries, title="Edit session", back="/workouts/"),
    )


@login_required
@require_POST
def remove_measurement(request, key):
    uid = request.user.pk
    if not ObjectId.is_valid(key) or not Snapshot.objects(user_id=uid, pk=key).delete():
        raise Http404
    latest = Snapshot.objects(user_id=uid).order_by("-recorded_at", "-id").first()
    if latest:
        Profile.objects(user_id=uid).update_one(
            upsert=True, set__targets=latest.profile
        )
    else:
        Profile.objects(user_id=uid).delete()
    messages.success(
        request, "Measurement removed. Targets now reflect your latest saved entry."
    )
    return redirect("/profile/")


@api_view(["GET"])
def progress(request):
    uid = request.user.pk
    summary = stats(uid)
    summary["measurements"] = [
        dict(date=s.recorded_at, weight_kg=s.weight_kg, bmi=s.bmi)
        for s in Snapshot.objects(user_id=uid).order_by("recorded_at", "id")
    ]
    return Response(summary)
