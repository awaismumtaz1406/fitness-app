import mongoengine as m
from django.utils import timezone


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
    category = m.StringField(default="Strength")
    calories_burned = m.IntField(default=0)
    created_at = m.DateTimeField(default=timezone.now)
    updated_at = m.DateTimeField(default=timezone.now)
    normalized = m.ListField(m.StringField())
    meta = {
        "collection": "workout_logs",
        "indexes": [
            ("user_id", "-date"),
            ("user_id", "category", "-date"),
            ("user_id", "normalized", "-date"),
        ],
    }
