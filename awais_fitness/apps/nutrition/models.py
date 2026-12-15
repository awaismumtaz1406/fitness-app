import mongoengine as m
from django.utils import timezone


class Checklist(m.Document):
    user_id = m.IntField()
    day = m.StringField()
    goal = m.StringField()
    done = m.ListField(m.IntField())
    meta = {"indexes": [{"fields": ["user_id", "day", "goal"], "unique": True}]}


class NutritionLog(m.Document):
    user_id = m.IntField(required=True)
    meal_name = m.StringField(required=True)
    meal_type = m.StringField(required=True)
    calories = m.IntField(required=True, min_value=0)
    protein_g = m.FloatField(min_value=0)
    carbs_g = m.FloatField(min_value=0)
    fats_g = m.FloatField(min_value=0)
    serving_size = m.StringField()
    notes = m.StringField()
    date_logged = m.DateTimeField(required=True)
    created_at = m.DateTimeField(default=timezone.now)
    updated_at = m.DateTimeField(default=timezone.now)
    meta = {
        "collection": "nutrition_logs",
        "indexes": [
            ("user_id", "-date_logged"),
            ("user_id", "meal_type", "-date_logged"),
        ],
    }


class WaterLog(m.Document):
    user_id = m.IntField(required=True)
    date = m.StringField(required=True)
    amount_ml = m.IntField(min_value=0, default=0)
    updated_at = m.DateTimeField(default=timezone.now)
    meta = {
        "collection": "water_logs",
        "indexes": [dict(fields=["user_id", "date"], unique=True)],
    }
