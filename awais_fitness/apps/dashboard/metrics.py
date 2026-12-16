from django import forms
from django.conf import settings
from django.utils import timezone

from .models import Profile, Snapshot

levels = {
    "Sedentary": 1.2,
    "Light": 1.375,
    "Moderate": 1.55,
    "Very active": 1.725,
    "Athlete": 1.9,
}


class Metrics(forms.Form):
    full_name = forms.CharField(max_length=100, required=False)
    water_target_ml = forms.IntegerField(
        required=False, min_value=250, max_value=10000, initial=settings.WATER_TARGET_ML
    )
    gender = forms.ChoiceField(choices=[("male", "Male"), ("female", "Female")])
    age = forms.IntegerField(min_value=18, max_value=100)
    height_cm = forms.FloatField(min_value=100, max_value=250)
    weight_kg = forms.FloatField(min_value=30, max_value=400)
    goal_weight_kg = forms.FloatField(min_value=30, max_value=400)
    activity = forms.ChoiceField(
        choices=list(
            zip(
                levels,
                [
                    "Sedentary",
                    "Lightly Active",
                    "Moderately Active",
                    "Very Active",
                    "Extremely Active",
                ],
                strict=False,
            )
        )
    )
    goal = forms.ChoiceField(
        choices=[
            ("maintain", "Maintain Fitness"),
            ("bulk", "Build Muscle"),
            ("cut", "Lose Weight"),
        ]
    )


def category(bmi):
    return (
        "Underweight"
        if bmi < 18.5
        else "Normal"
        if bmi < 25
        else "Overweight"
        if bmi < 30
        else "Obese"
    )


def calculate(data):
    data = {k: data[k] for k in Metrics.base_fields if k in data}
    data["water_target_ml"] = data.get("water_target_ml") or settings.WATER_TARGET_ML
    w, h = data["weight_kg"], data["height_cm"]
    bmr = (
        10 * w + 6.25 * h - 5 * data["age"] + (5 if data["gender"] == "male" else -161)
    )
    tdee = round(bmr * levels[data["activity"]])
    factor, p, f = {
        "maintain": (1, 0.25, 0.30),
        "bulk": (1.1, 0.25, 0.25),
        "cut": (0.9, 0.30, 0.30),
    }[data["goal"]]
    kcal = round(tdee * factor)
    return dict(
        data,
        bmi_category=category(w / (h / 100) ** 2),
        bmi=round(w / (h / 100) ** 2, 1),
        bmr=round(bmr),
        tdee=tdee,
        calories=kcal,
        macros=dict(
            protein=round(kcal * p / 4),
            carbs=round(kcal * (1 - p - f) / 4),
            fats=round(kcal * f / 9),
        ),
    )


def targets(uid):
    obj = Profile.objects(user_id=uid).first()
    return calculate(obj.targets) if obj and obj.targets else {}


def persist(uid, profile):
    now = timezone.now()
    Profile.objects(user_id=uid).update_one(
        upsert=True,
        set__targets=profile,
        set__updated_at=now,
        set_on_insert__created_at=now,
    )


def restore(uid):
    latest = Snapshot.objects(user_id=uid).order_by("-recorded_at", "-id").first()
    if latest:
        persist(
            uid,
            calculate(dict(targets(uid) or latest.profile, weight_kg=latest.weight_kg)),
        )
    else:
        Profile.objects(user_id=uid).update_one(
            set__targets={}, set__updated_at=timezone.now()
        )


def save(uid, data, explicit=False):
    profile = calculate(data)
    old = targets(uid)
    if explicit or any(
        old.get(k) != profile.get(k) for k in ("weight_kg", "height_cm", "gender")
    ):
        Snapshot(
            user_id=uid,
            weight_kg=data["weight_kg"],
            bmi=profile["bmi"],
            profile=profile,
        ).save()
    persist(uid, profile)
    return profile
