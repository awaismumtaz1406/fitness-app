from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import User

from .models import Account


def principal(account):
    # Use a transient Django principal. Only MongoEngine persists credentials.
    return User(
        pk=account.pk,
        username=account.username,
        email=account.email,
        password=account.password_hash,
    )


class MongoBackend:
    def authenticate(self, request, username=None, password=None):
        account = Account.objects(username=username.strip().lower()).first()
        if not account:
            make_password(password)
        elif check_password(password, account.password_hash):
            return principal(account)

    def get_user(self, user_id):
        account = Account.objects(pk=user_id).first()
        if account:
            return principal(account)
