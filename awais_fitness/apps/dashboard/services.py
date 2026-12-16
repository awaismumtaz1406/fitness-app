from datetime import timedelta

from django.utils import timezone

from apps.nutrition.models import NutritionLog, WaterLog
from apps.nutrition.services import water
from apps.workouts.models import Workout
from apps.workouts.services import stats, workout_page

from .common import midnight, period
from .metrics import targets
from .models import Snapshot

macros = ("protein_g", "carbs_g", "fats_g")


def daily(uid, start, end):
    rows = {}
    day = start
    while day <= end:
        rows[day.isoformat()] = dict(
            date=day.isoformat(),
            weight=None,
            water=None,
            calories=0,
            burned=0,
            workouts=0,
            meals=0,
            protein_g=0,
            carbs_g=0,
            fats_g=0,
        )
        day += timedelta(days=1)
    low, high = midnight(start), midnight(end + timedelta(days=1))
    for meal in (
        NutritionLog.objects(user_id=uid, date_logged__gte=low, date_logged__lt=high)
        .only("date_logged", "calories", *macros)
        .no_cache()
    ):
        row = rows[timezone.localdate(meal.date_logged).isoformat()]
        row["meals"] += 1
        for key in ("calories", *macros):
            row[key] += getattr(meal, key) or 0
    for log in (
        Workout.objects(user_id=uid, date__gte=low, date__lt=high)
        .only("date", "calories_burned")
        .no_cache()
    ):
        row = rows[timezone.localdate(log.date).isoformat()]
        row["burned"] += log.calories_burned or 0
        row["workouts"] += 1
    for bucket in WaterLog.objects(
        user_id=uid, date__gte=start.isoformat(), date__lte=end.isoformat()
    ):
        rows[bucket.date]["water"] = bucket.amount_ml
    return list(rows.values())


def today_summary(uid, p, day=None):
    day = day or timezone.localdate()
    row = daily(uid, day, day)[0]
    return dict(
        consumed=row["calories"],
        burned=row["burned"],
        net=row["calories"] - row["burned"],
        remaining=p["calories"] - row["calories"] if p else None,
        macros={k: round(row[k], 2) for k in macros},
        meals=row["meals"],
        water=water(uid, p),
    )


def analytics(uid, params):
    start, end = period(params)
    rows = daily(uid, start, end)
    measurements = []
    for item in (
        Snapshot.objects(
            user_id=uid,
            recorded_at__gte=midnight(start),
            recorded_at__lt=midnight(end + timedelta(days=1)),
        )
        .only("weight_kg", "recorded_at", "bmi")
        .order_by("recorded_at", "id")
        .no_cache()
    ):
        rows[(timezone.localdate(item.recorded_at) - start).days]["weight"] = (
            item.weight_kg
        )
        measurements.append(
            dict(date=item.recorded_at, weight_kg=item.weight_kg, bmi=item.bmi)
        )
    selected = workout_page(uid, {**params, "start": start, "end": end})["results"]
    summary = stats(uid, selected, start=start, end=end)
    weeks = {}
    for index, row in enumerate(rows):
        day = start + timedelta(days=index)
        monday = (day - timedelta(days=day.weekday())).isoformat()
        weeks[monday] = weeks.get(monday, 0) + row["workouts"]
    return dict(
        **summary,
        daily=rows,
        measurements=measurements,
        weeks=weeks,
        distribution=[round(sum(r[k] for r in rows), 1) for k in macros],
    )


def dashboard(uid):
    p = targets(uid)
    return dict(profile=p, today=today_summary(uid, p), **stats(uid, []))
