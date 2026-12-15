import os

os.environ.update(
    DEBUG="True", SECRET_KEY="test-only", MONGODB_URI="mongodb://localhost"
)
from .settings import *
import mongomock

mongoengine.disconnect()
mongoengine.connect(
    "fitness_test", mongo_client_class=mongomock.MongoClient, tz_aware=True
)
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
