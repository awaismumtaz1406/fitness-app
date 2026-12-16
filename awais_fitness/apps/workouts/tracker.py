from django import forms
from django.utils import timezone

from apps.dashboard.common import LogDate, midnight

from .models import Movement, Workout

categories = [
    (v, v) for v in ("Strength", "Cardio", "Flexibility", "HIIT", "Bodyweight")
]


plan = {
    "Chest": ["Bench Press", "Incline Dumbbell Press", "Cable Fly"],
    "Back": ["Pull-ups", "Barbell Rows", "Lat Pulldown", "Deadlift"],
    "Shoulders": ["Overhead Press", "Lateral Raises", "Face Pulls"],
    "Arms": ["Biceps Curls", "Triceps Pushdown", "Hammer Curls"],
    "Legs": ["Squats", "Lunges", "Leg Press"],
    "Abs & Core": ["Crunches", "Planks", "Russian Twists"],
}


def library(uid):
    items = {k: v.copy() for k, v in plan.items()}
    for move in Movement.objects(user_id=uid):
        items.setdefault(move.group, []).append(move.name)
    return items


class Entry(forms.Form):
    group = forms.ChoiceField(choices=[(k, k) for k in [*plan, "Full body"]])
    exercise = forms.CharField(max_length=64)
    sets = forms.IntegerField(required=False, min_value=1, max_value=50)
    reps = forms.IntegerField(required=False, min_value=1, max_value=1000)
    weight_kg = forms.FloatField(required=False, min_value=0, max_value=1000)
    rest_seconds = forms.IntegerField(required=False, min_value=0, max_value=1800)
    rpe = forms.IntegerField(required=False, min_value=1, max_value=10)


class Session(forms.Form):
    title = forms.CharField(required=False, max_length=100)
    category = forms.ChoiceField(choices=categories, required=False, initial="Strength")
    date_logged = LogDate(required=False)
    calories_burned = forms.IntegerField(
        required=False, min_value=0, max_value=15000, label="Estimated calories burned"
    )
    duration_mins = forms.IntegerField(min_value=1, max_value=600)
    notes = forms.CharField(max_length=500, required=False)


def record(uid, session, rows, existing=None):
    items = library(uid)
    exercises = []
    for row in rows:
        if not row:
            continue
        row = {
            **row,
            "sets": row.get("sets") or 1,
            "reps": row.get("reps") or 0,
            "weight_kg": row.get("weight_kg") or 0,
            "rest_seconds": row.get("rest_seconds") or 0,
        }
        group = row["group"]
        items.setdefault(group, [])
        name = " ".join(row["exercise"].split())
        name = next((x for x in items[group] if x.casefold() == name.casefold()), name)
        if name not in items[group]:
            Movement.objects(user_id=uid, group=group, name=name).update_one(
                upsert=True, set__name=name
            )
            items[group].append(name)
        sets = [
            {k: row[k] for k in ("reps", "weight_kg", "rest_seconds", "rpe")}
            for _ in range(row["sets"])
        ]
        exercises.append(dict(name=name, muscle_group=group, sets=sets))
    day = session.get("date_logged")
    previous = existing.date if existing else timezone.now()
    fields = dict(
        workout_title=session.get("title") or rows[0]["group"],
        exercises=exercises,
        category=session.get("category") or "Strength",
        duration_mins=session["duration_mins"],
        notes=session["notes"],
        calories_burned=session.get("calories_burned") or 0,
        normalized=list(dict.fromkeys(e["name"].casefold() for e in exercises)),
        updated_at=timezone.now(),
        date=previous
        if not day or day == timezone.localdate(previous)
        else midnight(day),
    )
    if existing:
        return Workout.objects(user_id=uid, pk=existing.pk).update_one(
            **{"set__" + k: v for k, v in fields.items()}
        )
    return Workout(user_id=uid, **fields).save()
