from django import forms
from rest_framework.decorators import api_view
from rest_framework.exceptions import MethodNotAllowed, ValidationError
from rest_framework.response import Response

from .common import filters, listing, owned, payload, validated
from .metrics import Metrics, calculate, restore, save, targets
from .models import Snapshot


class Measurement(forms.Form):
    weight_kg = forms.FloatField(min_value=30, max_value=400)


@api_view(["GET", "PATCH"])
def profile(request):
    uid = request.user.pk
    current = targets(uid)
    if request.method == "PATCH":
        values = payload(request.data, Metrics.base_fields)
        current = save(uid, validated(Metrics({**current, **values})))
    return Response(current)


def measurement(obj):
    return dict(
        id=str(obj.pk),
        recorded_at=obj.recorded_at,
        weight_kg=obj.weight_kg,
        bmi=obj.bmi,
    )


@api_view(["GET", "POST", "PATCH", "DELETE"])
def measurements(request, key=None):
    uid = request.user.pk
    obj = owned(Snapshot, uid, key) if key else None
    if request.method == "GET":
        return Response(
            measurement(obj)
            if obj
            else listing(
                Snapshot.objects(user_id=uid),
                filters(request),
                "recorded_at",
                measurement,
            )
        )
    if obj and request.method == "DELETE":
        obj.delete()
        restore(uid)
        return Response(status=204)
    if (key and request.method == "PATCH") or (not key and request.method == "POST"):
        values = validated(Measurement(payload(request.data, Measurement.base_fields)))
        if obj:
            updated = calculate({**obj.profile, **values})
            obj.update(
                set__weight_kg=values["weight_kg"],
                set__bmi=updated["bmi"],
                set__profile=updated,
            )
            restore(uid)
            return Response(measurement(obj.reload()))
        current = targets(uid)
        if not current:
            raise ValidationError("Complete your profile first.")
        save(uid, {**current, **values}, explicit=True)
        return Response(
            measurement(
                Snapshot.objects(user_id=uid).order_by("-recorded_at", "-id").first()
            ),
            status=201,
        )
    raise MethodNotAllowed(request.method)
