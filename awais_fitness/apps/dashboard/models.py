import mongoengine as m
from django.utils import timezone


class Snapshot(m.Document):
    user_id = m.IntField(required=True)
    recorded_at = m.DateTimeField(default=timezone.now)
    weight_kg = m.FloatField(required=True)
    bmi = m.FloatField(required=True)
    profile = m.DictField(required=True)
    meta = {"collection": "weight_logs", "indexes": [("user_id", "-recorded_at")]}


class Profile(m.Document):
    user_id = m.IntField(unique=True)
    created_at = m.DateTimeField(default=timezone.now)
    updated_at = m.DateTimeField(default=timezone.now)
    targets = m.DictField()
    meta = {"collection": "user_profiles"}
