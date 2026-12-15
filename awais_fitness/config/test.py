import os

os.environ.update(
    DEBUG="True", SECRET_KEY="test-only", MONGODB_URI="mongodb://localhost"
)
import mongoengine  # noqa: E402
import mongomock  # noqa: E402

from .settings import *  # noqa: F403, E402

mongoengine.disconnect()
mongoengine.connect(
    "fitness_test", mongo_client_class=mongomock.MongoClient, tz_aware=True
)
GEMINI_API_KEY = ""
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
