from django import forms
from django.contrib.auth import login
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.shortcuts import redirect, render
from mongoengine import NotUniqueError, ValidationError

from .models import Account
from .recovery import limited


class Signup(UserCreationForm):
    email = forms.EmailField()

    class Meta:
        model = User
        fields = ("username", "email")

    def validate_unique(self):
        # MongoDB unique indexes enforce both fields atomically.
        pass

    def clean_username(self):
        return self.cleaned_data["username"].lower()


def access(request, signup=False):
    if request.user.is_authenticated:
        return redirect("/")
    data = request.POST if request.method == "POST" else None
    form = Signup(data) if signup else AuthenticationForm(request, data=data)
    if data is not None and limited(
        "signup" if signup else "login",
        request.META.get("REMOTE_ADDR"),
        20 if signup else 10,
    ):
        messages.error(request, "Too many attempts. Try again in five minutes.")
        return render(
            request,
            "access.html",
            dict(
                form=Signup() if signup else AuthenticationForm(request), signup=signup
            ),
            status=429,
        )
    if form.is_valid():
        if signup:
            user = form.save(commit=False)
            try:
                account = Account(
                    username=user.username,
                    email=user.email.lower(),
                    password_hash=user.password,
                ).save()
            except (NotUniqueError, ValidationError):
                form.add_error(
                    None, "Username or email unavailable. Check your details."
                )
                return render(request, "access.html", {"form": form, "signup": signup})
            user.pk = account.pk
        else:
            user = form.get_user()
        login(request, user)
        return redirect("/")
    return render(request, "access.html", {"form": form, "signup": signup})


from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm


@login_required
def password(request):
    form = PasswordChangeForm(
        request.user, request.POST if request.method == "POST" else None
    )
    if form.is_valid():
        previous = request.user.password
        user = form.save(commit=False)
        if Account.objects(pk=user.pk, password_hash=previous).update_one(
            set__password_hash=user.password
        ):
            update_session_auth_hash(request, user)
            messages.success(request, "Password changed.")
            return redirect("/profile/")
        form.add_error(None, "Sign in again and retry.")
    return render(
        request, "edit.html", dict(form=form, title="Change password", back="/profile/")
    )
