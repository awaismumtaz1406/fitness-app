from rest_framework.decorators import api_view
from rest_framework.exceptions import MethodNotAllowed, ValidationError
from rest_framework.response import Response

from apps.dashboard.common import filters, owned, payload, validated
from apps.dashboard.metrics import targets

from .forms import Meal, Water
from .models import NutritionLog
from .services import meal_data, meals_page, save_meal, water


@api_view(["GET", "POST", "PATCH", "DELETE"])
def nutrition(request, key=None):
    uid = request.user.pk
    row = owned(NutritionLog, uid, key) if key else None
    if request.method == "GET":
        return Response(meal_data(row) if key else meals_page(uid, filters(request)))
    if key and request.method == "DELETE":
        row.delete()
        return Response(status=204)
    if request.method == ("PATCH" if key else "POST"):
        row = save_meal(uid, payload(request.data, Meal.base_fields), row)
        if not row:
            return Response(status=404)
        return Response(meal_data(row), status=200 if key else 201)
    raise MethodNotAllowed(request.method)


@api_view(["GET", "POST"])
def intake(request, action=None):
    if request.method != ("POST" if action else "GET"):
        raise MethodNotAllowed(request.method)
    amount = 250
    if action and request.data != {}:
        if action == "reset":
            raise ValidationError("Use an empty object to reset.")
        amount = validated(Water(payload(request.data, Water.base_fields)))["amount_ml"]
    return Response(water(request.user.pk, targets(request.user.pk), action, amount))
