from django import forms
from django.contrib.auth import login
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from mongoengine import NotUniqueError, ValidationError
from .models import Account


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
