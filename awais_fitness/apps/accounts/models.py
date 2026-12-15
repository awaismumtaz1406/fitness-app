import mongoengine as m
from django.utils import timezone


class Account(m.Document):
    id = m.SequenceField(primary_key=True)
    username = m.StringField(required=True, unique=True)
    email = m.EmailField(required=True, unique=True)
    password_hash = m.StringField(required=True)
    role = m.StringField(default="client", choices=("client", "coach"))
    created_at = m.DateTimeField(default=timezone.now)
    meta = {"collection": "users"}
