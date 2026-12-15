from datetime import timedelta
from hashlib import sha256

from django import forms
from django.contrib import messages
from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth.tokens import default_token_generator as tokens
from django.core.mail import send_mail
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from mongoengine.connection import get_db
from pymongo import ReturnDocument

from .backend import principal
from .models import Account


def limited(scope, identity, maximum=10):
    now = timezone.now()
    key = sha256(
        f"{scope}:{identity}:{int(now.timestamp()) // 300}".encode()
    ).hexdigest()
    collection = get_db().limits
    collection.create_index("expires", expireAfterSeconds=0)
    counter = collection.find_one_and_update(
        {"_id": key},
        {
            "$inc": {"count": 1},
            "$setOnInsert": {"expires": now + timedelta(minutes=10)},
        },
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return counter["count"] > maximum


class Recovery(forms.Form):
    email = forms.EmailField()


def forgot(request):
    form = Recovery(request.POST if request.method == "POST" else None)
    if form.is_valid():
        if limited("recovery", request.META.get("REMOTE_ADDR"), 5):
            return render(
                request,
                "edit.html",
                dict(form=form, title="Try again in five minutes", back="/login/"),
                status=429,
            )
        account = Account.objects(email=form.cleaned_data["email"].lower()).first()
        if account:
            token = tokens.make_token(principal(account))
            url = request.build_absolute_uri(f"/reset/{account.pk}/{token}/")
            send_mail(
                "Reset your Awais Fitness password",
                f"Use this link within 30 minutes. Ignore this email if you did not request it.\n{url}",
                None,
                [account.email],
                fail_silently=True,
            )
        messages.info(
            request, "If the account exists, check your email for a reset link."
        )
        return redirect("/login/")
    return render(
        request,
        "edit.html",
        dict(
            form=form, title="Forgot password", submit="Send reset link", back="/login/"
        ),
    )


def reset(request, uid, token):
    account = Account.objects(pk=uid).first() if uid < 2**63 else None
    if not account or not tokens.check_token(principal(account), token):
        raise Http404
    form = SetPasswordForm(
        principal(account), request.POST if request.method == "POST" else None
    )
    if form.is_valid():
        user = form.save(commit=False)
        if not Account.objects(pk=uid, password_hash=account.password_hash).update_one(
            set__password_hash=user.password
        ):
            raise Http404
        messages.success(request, "Password updated. Sign in with your new password.")
        return redirect("/login/")
    return render(
        request, "edit.html", dict(form=form, title="Reset password", back="/login/")
    )
