from django.conf import settings
from django.utils import timezone
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from apps.dashboard.common import listing, midnight, validated

from .forms import Meal
from .models import NutritionLog, WaterLog


def meal_data(row):
    data = {k: getattr(row, k) for k in Meal.base_fields}
    data.update(id=str(row.pk), date_logged=timezone.localdate(row.date_logged))
    return data


def meals_page(uid, params):
    query = NutritionLog.objects(user_id=uid)
    if params.get("meal_type"):
        query = query(meal_type=params["meal_type"])
    if params.get("q"):
        query = query(meal_name__icontains=params["q"])
    return listing(query, params, "date_logged", meal_data)


def save_meal(uid, data, row=None):
    initial = meal_data(row) if row else {"date_logged": timezone.localdate()}
    values = validated(Meal({**initial, **data}))
    values.update(
        date_logged=midnight(values["date_logged"]), updated_at=timezone.now()
    )
    if not row:
        return NutritionLog(user_id=uid, **values).save()
    return NutritionLog.objects(user_id=uid, pk=row.pk).modify(
        new=True, **{"set__" + k: v for k, v in values.items()}
    )


def water(uid, profile, action=None, amount=250):
    key = {"user_id": uid, "date": timezone.localdate().isoformat()}
    collection = WaterLog._get_collection()
    if action:
        current = {"$ifNull": ["$amount_ml", 0]}
        value = {
            "increment": {"$add": [current, amount]},
            "decrement": {"$max": [0, {"$subtract": [current, amount]}]},
            "reset": 0,
        }[action]
        update = [{"$set": {"amount_ml": value, "updated_at": timezone.now()}}]
        try:
            row = collection.find_one_and_update(
                key, update, upsert=True, return_document=ReturnDocument.AFTER
            )
        except DuplicateKeyError:
            row = collection.find_one_and_update(
                key, update, return_document=ReturnDocument.AFTER
            )
    else:
        row = collection.find_one(key)
    total = row["amount_ml"] if row else 0
    target = profile.get("water_target_ml", settings.WATER_TARGET_ML)
    return dict(
        date=key["date"],
        amount_ml=total,
        target_ml=target,
        percent=round(100 * total / target, 1),
    )
