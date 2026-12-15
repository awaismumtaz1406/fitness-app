"""Isolated local preview with normal password hashing."""

import os
import secrets
import mongomock

os.environ.update(
    DEBUG="True",
    SECRET_KEY=secrets.token_urlsafe(64),
    MONGODB_URI="mongodb://localhost",
    MONGODB_NAME="preview",
    ALLOWED_HOSTS="localhost,127.0.0.1",
)
from .settings import *

mongoengine.disconnect()
mongoengine.connect("preview", mongo_client_class=mongomock.MongoClient, tz_aware=True)
SESSION_COOKIE_NAME = "fitness_preview"
CSRF_COOKIE_NAME = "fitness_preview_csrf"
TEMPLATES[0]["OPTIONS"]["context_processors"].append("config.demo.banner")


def banner(request):
    return {"demo": True}
