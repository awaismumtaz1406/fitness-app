from datetime import timedelta

from django.utils import timezone
from mongoengine import Q

from apps.dashboard.common import listing

from .models import Workout


def session_data(log):
    return dict(
        id=str(log.pk),
        date_logged=timezone.localdate(log.date),
        title=log.workout_title,
        category=log.category,
        duration_mins=log.duration_mins,
        notes=log.notes,
        calories_burned=log.calories_burned,
        exercises=[
            dict(
                group=e["muscle_group"],
                exercise=e["name"],
                sets=len(e["sets"]),
                **dict(e["sets"][0], reps=e["sets"][0]["reps"] or None),
            )
            for e in log.exercises
        ],
    )


def workout_page(uid, params):
    query = Workout.objects(user_id=uid)
    if params.get("category"):
        category = params["category"]
        query = (
            query(Q(category=category) | Q(category__exists=False))
            if category == "Strength"
            else query(category=category)
        )
    if params.get("q"):
        query = query(exercises__name__icontains=params["q"])
    return listing(query, params, "date", session_data)


def stats(uid, selected=None, start=None, end=None):
    # Stream only date and exercise data. PRs must include earlier baselines.
    today = timezone.localdate()
    monday = today - timedelta(days=today.weekday())
    start = start or today - timedelta(days=29)
    end = end or today
    best, strength, names = {}, {}, {}
    history = []
    days = [0] * 7
    weeks = set()
    volume = weekly = minutes = prs = total = 0
    selected = {
        s["id"]: s
        for s in (
            selected if selected is not None else workout_page(uid, {})["results"]
        )
    }
    logs = (
        Workout.objects(user_id=uid)
        .only("date", "duration_mins", "exercises")
        .order_by("date", "id")
        .as_pymongo()
        .no_cache()
    )
    for row in logs:
        total += 1
        date = timezone.localdate(row["date"])
        week = date - timedelta(days=date.weekday())
        weeks.add(week)
        current = week == monday
        if current:
            days[date.weekday()] += 1
            minutes += row["duration_mins"]
        peaks = {}
        for index, ex in enumerate(row["exercises"]):
            key = " ".join(ex["name"].casefold().split())
            names.setdefault(key, ex["name"])
            load = max(s["weight_kg"] for s in ex["sets"])
            if key not in peaks or peaks[key][0] < load:
                peaks[key] = (load, index)
            work = sum(s["weight_kg"] * s["reps"] for s in ex["sets"])
            volume += work
            if current:
                weekly += work
        session = selected.get(str(row["_id"]))
        for key, (load, index) in peaks.items():
            pr = key in best and load > best[key]
            prs += int(pr)
            best[key] = max(load, best.get(key, 0))
            if start <= date <= end and load:
                strength.setdefault(names[key], []).append([date.isoformat(), load])
            if session:
                session["exercises"][index]["pr"] = pr
        if session:
            for ex in session["exercises"]:
                history.append(
                    dict(
                        session_id=session["id"],
                        date=date,
                        name=ex["exercise"],
                        group=ex["group"],
                        sets=ex["sets"],
                        reps=ex["reps"],
                        weight=ex["weight_kg"],
                        rest=ex["rest_seconds"],
                        pr=ex.get("pr", False),
                        notes=session["notes"],
                        minutes=session["duration_mins"],
                    )
                )
    week = monday if monday in weeks else monday - timedelta(days=7)
    streak = 0
    while week in weeks:
        streak += 1
        week -= timedelta(days=7)
    return dict(
        history=history[::-1],
        weekly_sessions=sum(days),
        weekly_minutes=minutes,
        days=list(
            zip(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], days, strict=False)
        ),
        weekly_volume=round(weekly, 2),
        volume=round(volume, 2),
        streak=streak,
        strength=strength,
        total_workouts=total,
        personal_records=prs,
        today_workouts=days[today.weekday()],
    )
