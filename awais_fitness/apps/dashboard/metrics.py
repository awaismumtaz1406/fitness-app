from django import forms
from .models import Snapshot, Profile

levels = {
    "Sedentary": 1.2,
    "Light": 1.375,
    "Moderate": 1.55,
    "Very active": 1.725,
    "Athlete": 1.9,
}


class Metrics(forms.Form):
    gender = forms.ChoiceField(choices=[("male", "Male"), ("female", "Female")])
    age = forms.IntegerField(min_value=18, max_value=100)
    height_cm = forms.FloatField(min_value=100, max_value=250)
    weight_kg = forms.FloatField(min_value=30, max_value=400)
    goal_weight_kg = forms.FloatField(min_value=30, max_value=400)
    activity = forms.ChoiceField(choices=[(x, x) for x in levels])
    goal = forms.ChoiceField(
        choices=[
            ("maintain", "Maintenance"),
            ("bulk", "Weight gain"),
            ("cut", "Weight loss"),
        ]
    )


def calculate(data):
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


def save(uid, data):
    profile = calculate(data)
    Snapshot(
        user_id=uid, weight_kg=data["weight_kg"], bmi=profile["bmi"], profile=profile
    ).save()
    Profile.objects(user_id=uid).update_one(upsert=True, set__targets=profile)
