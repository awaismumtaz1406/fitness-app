from datetime import timedelta

from django.utils import timezone

from apps.dashboard.models import Profile
from apps.workouts.tracker import Workout


def build_context(uid):
    profile = Profile.objects(user_id=uid).first()
    now = timezone.now()
    logs = Workout.objects(
        user_id=uid, date__gte=now - timedelta(days=7), date__lte=now
    ).order_by("date")
    return {
        "targets": (
            {k: profile.targets[k] for k in ("goal", "tdee", "calories", "macros")}
            if profile
            else None
        ),
        "workouts": [
            dict(
                date=w.date.isoformat(),
                duration_mins=w.duration_mins,
                exercises=w.exercises,
            )
            for w in logs
        ],
    }
