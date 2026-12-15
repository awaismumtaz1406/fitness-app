from django import forms
from django.utils import timezone
import mongoengine as m

plan = {
    "Chest": ["Bench Press", "Incline Dumbbell Press", "Cable Fly"],
    "Back": ["Pull-ups", "Barbell Rows", "Lat Pulldown", "Deadlift"],
    "Shoulders": ["Overhead Press", "Lateral Raises", "Face Pulls"],
    "Arms": ["Biceps Curls", "Triceps Pushdown", "Hammer Curls"],
    "Legs": ["Squats", "Lunges", "Leg Press"],
    "Abs & Core": ["Crunches", "Planks", "Russian Twists"],
}


class Movement(m.Document):
    user_id = m.IntField()
    group = m.StringField()
    name = m.StringField()
    meta = {"indexes": [{"fields": ["user_id", "group", "name"], "unique": True}]}


class Workout(m.Document):
    user_id = m.IntField(required=True)
    date = m.DateTimeField(default=timezone.now)
    workout_title = m.StringField()
    exercises = m.ListField(m.DictField(), required=True)
    duration_mins = m.IntField()
    notes = m.StringField()
    meta = {"collection": "workout_logs", "indexes": [("user_id", "-date")]}


def library(uid):
    items = {k: v.copy() for k, v in plan.items()}
    for move in Movement.objects(user_id=uid):
        items[move.group].append(move.name)
    return items


class Entry(forms.Form):
    group = forms.ChoiceField(choices=[(k, k) for k in plan])
    exercise = forms.CharField(max_length=64)
    sets = forms.IntegerField(min_value=1, max_value=50)
    reps = forms.IntegerField(min_value=1, max_value=1000)
    weight_kg = forms.FloatField(min_value=0, max_value=1000)
    rest_seconds = forms.IntegerField(min_value=0, max_value=1800)
    rpe = forms.IntegerField(required=False, min_value=1, max_value=10)


class Session(forms.Form):
    duration_mins = forms.IntegerField(min_value=1, max_value=600)
    notes = forms.CharField(max_length=500, required=False)


def record(uid, session, rows, existing=None):
    items = library(uid)
    exercises = []
    for row in rows:
        group = row["group"]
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
    fields = dict(workout_title=rows[0]["group"], exercises=exercises, **session)
    if existing:
        return Workout.objects(user_id=uid, pk=existing.pk).update_one(
            **{"set__" + k: v for k, v in fields.items()}
        )
    return Workout(user_id=uid, **fields).save()


def stats(uid):
    history = []
    volume = 0
    weeks = set()
    best = {}
    strength = {}
    today = timezone.localdate()
    monday = today.toordinal() - today.weekday()
    days = [0] * 7
    minutes = 0
    for log in Workout.objects(user_id=uid).order_by("date", "id"):
        date = timezone.localtime(log.date).date()
        offset = date.toordinal() - monday
        if 0 <= offset < 7:
            days[offset] += 1
            minutes += log.duration_mins
        weeks.add(date.toordinal() - date.weekday())
        for ex in log.exercises:
            name = ex["name"]
            key = name.casefold()
            sets = ex["sets"]
            weight = max(s["weight_kg"] for s in sets)
            volume += sum(s["weight_kg"] * s["reps"] for s in sets)
            pr = key in best and weight > best[key]
            best[key] = max(best.get(key, 0), weight)
            strength.setdefault(name, []).append([date.isoformat(), weight])
            history.append(
                dict(
                    date=date,
                    session_id=str(log.pk),
                    name=name,
                    group=ex["muscle_group"],
                    sets=len(sets),
                    reps=sets[0]["reps"],
                    weight=weight,
                    pr=pr,
                    rest=sets[0]["rest_seconds"],
                    notes=log.notes,
                    minutes=log.duration_mins,
                )
            )
    today = timezone.localdate()
    week = today.toordinal() - today.weekday()
    if week not in weeks:
        week -= 7
    streak = 0
    while week in weeks:
        streak += 1
        week -= 7
    return dict(
        history=history[::-1],
        weekly_sessions=sum(days),
        weekly_minutes=minutes,
        days=list(zip(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], days)),
        volume=round(volume, 1),
        streak=streak,
        strength=strength,
    )
