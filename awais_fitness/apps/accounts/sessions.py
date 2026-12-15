"""Revocable sessions. Only opaque random IDs reach the browser."""

from django.contrib.sessions.backends.base import CreateError, SessionBase, UpdateError
from django.utils import timezone
from mongoengine.connection import get_db
from pymongo.errors import DuplicateKeyError


class SessionStore(SessionBase):
    @property
    def collection(self):
        return get_db().sessions

    def exists(self, session_key):
        return self.collection.find_one({"_id": session_key}, {"_id": 1}) is not None

    def load(self):
        row = self.collection.find_one(
            {"_id": self.session_key, "expires": {"$gt": timezone.now()}}
        )
        if row:
            return self.decode(row["data"])
        self._session_key = None
        return {}

    def create(self):
        while True:
            self._session_key = self._get_new_session_key()
            try:
                self.save(must_create=True)
                self.modified = True
                return
            except CreateError:
                continue

    def save(self, must_create=False):
        if self.session_key is None:
            return self.create()
        data = self._get_session(no_load=must_create)
        row = {
            "_id": self.session_key,
            "expires": self.get_expiry_date(),
            "data": self.encode(data),
        }
        if must_create:
            self.collection.create_index("expires", expireAfterSeconds=0)
            try:
                self.collection.insert_one(row)
            except DuplicateKeyError as exc:
                raise CreateError from exc
        elif not self.collection.replace_one(
            {"_id": self.session_key}, row
        ).matched_count:
            raise UpdateError

    def delete(self, session_key=None):
        self.collection.delete_one({"_id": session_key or self.session_key})

    @classmethod
    def clear_expired(cls):
        get_db().sessions.delete_many({"expires": {"$lte": timezone.now()}})
