from datetime import timedelta

from django.utils import timezone

from apps.dashboard.metrics import targets
from apps.dashboard.models import Snapshot
from apps.dashboard.services import today_summary
from apps.workouts.models import Workout


def build_context(uid, personalized=False):
    p = targets(uid)
    logs = (
        Workout.objects(user_id=uid)
        .order_by("-date", "-id")
        .only("date", "duration_mins", "exercises", "category", "calories_burned")
    )
    # Preserve the rolling week contract for the original read-only endpoint.
    if not personalized:
        logs = logs(date__gte=timezone.now() - timedelta(days=7))
    result = dict(
        targets={
            k: p[k]
            for k in (
                "goal",
                "weight_kg",
                "goal_weight_kg",
                "bmi",
                "bmi_category",
                "bmr",
                "tdee",
                "calories",
                "macros",
                "water_target_ml",
            )
        }
        if p
        else None,
        workouts=[
            dict(
                date=w.date.isoformat(),
                category=w.category,
                duration_mins=w.duration_mins,
                calories_burned=w.calories_burned,
                exercises=[
                    dict(
                        name="Custom exercise" if "@" in e["name"] else e["name"],
                        sets=len(e["sets"]),
                        peak_kg=max(s["weight_kg"] for s in e["sets"]),
                        reps=sum(s["reps"] for s in e["sets"]),
                    )
                    for e in w.exercises
                ],
            )
            for w in logs.limit(5)
        ],
    )
    if personalized or p or result["workouts"]:
        result.update(
            today=today_summary(uid, p),
            measurements=[
                dict(date=s.recorded_at.isoformat(), weight_kg=s.weight_kg)
                for s in Snapshot.objects(user_id=uid)
                .only("recorded_at", "weight_kg")
                .order_by("-recorded_at", "-id")
                .limit(5)
            ],
        )
    return result
