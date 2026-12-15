from django import forms

from apps.dashboard.common import LogDate

types = [(s, s) for s in ("Breakfast", "Lunch", "Dinner", "Snack")]


class Meal(forms.Form):
    meal_name = forms.CharField(max_length=100)
    meal_type = forms.ChoiceField(choices=types)
    date_logged = LogDate()
    calories = forms.IntegerField(min_value=0, max_value=15000)
    protein_g = forms.FloatField(min_value=0, max_value=1000, required=False)
    carbs_g = forms.FloatField(min_value=0, max_value=2000, required=False)
    fats_g = forms.FloatField(min_value=0, max_value=1000, required=False)
    serving_size = forms.CharField(max_length=80, required=False)
    notes = forms.CharField(max_length=500, required=False)


class Water(forms.Form):
    amount_ml = forms.IntegerField(min_value=1, max_value=5000)
