from datetime import datetime, time, timedelta

from bson import ObjectId
from django import forms
from django.http import Http404
from django.utils import timezone
from rest_framework.exceptions import ValidationError


def midnight(day):
    return timezone.make_aware(datetime.combine(day, time.min))


class LogDate(forms.DateField):
    def __init__(self, **kwargs):
        super().__init__(
            widget=forms.DateInput(attrs={"type": "date"}),
            initial=timezone.localdate,
            **kwargs,
        )

    def clean(self, value):
        day = super().clean(value)
        if (
            day
            and not timezone.localdate().replace(year=2000, month=1, day=1)
            <= day
            <= timezone.localdate()
        ):
            raise forms.ValidationError("Choose a date from 2000 through today.")
        return day


class Filters(forms.Form):
    start = LogDate(required=False)
    end = LogDate(required=False)
    q = forms.CharField(required=False, max_length=64)
    page = forms.IntegerField(required=False, min_value=1, max_value=100000)
    days = forms.TypedChoiceField(
        required=False,
        choices=[(x, x) for x in (7, 30, 90)],
        coerce=int,
        empty_value=30,
    )
    category = forms.ChoiceField(required=False)
    meal_type = forms.ChoiceField(required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.nutrition.forms import types
        from apps.workouts.tracker import categories

        self.fields["category"].choices = categories
        self.fields["meal_type"].choices = types

    def clean(self):
        d = super().clean()
        end = d.get("end") or timezone.localdate()
        if d.get("start") and d["start"] > end:
            raise forms.ValidationError("Start must precede end.")
        return d


def validated(form):
    if not form.is_valid():
        raise ValidationError(form.errors)
    return form.cleaned_data


def filters(request):
    return validated(Filters(request.GET))


def period(values):
    end = values.get("end") or timezone.localdate()
    start = values.get("start") or end - timedelta(days=values.get("days", 30) - 1)
    if (end - start).days > 365:
        raise ValidationError("Select up to 366 days.")
    return start, end


def owned(model, uid, key):
    obj = model.objects(user_id=uid, pk=key).first() if ObjectId.is_valid(key) else None
    if not obj:
        raise Http404
    return obj


def payload(data, fields):
    if (
        not isinstance(data, dict)
        or not data
        or set(data) - set(fields)
        or any(isinstance(v, (list, dict, bool)) for v in data.values())
    ):
        raise ValidationError("Expected an object containing editable fields only.")
    return data


def listing(query, params, field, serialize):
    if params.get("start"):
        query = query(**{field + "__gte": midnight(params["start"])})
    if params.get("end"):
        query = query(**{field + "__lt": midnight(params["end"] + timedelta(days=1))})
    page = params.get("page") or 1
    rows = list(query.order_by("-" + field, "-id").skip((page - 1) * 15).limit(16))
    return dict(
        results=[serialize(x) for x in rows[:15]], page=page, more=len(rows) > 15
    )
