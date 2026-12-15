from django.utils import timezone
import mongoengine as m


class Checklist(m.Document):
    user_id = m.IntField()
    day = m.StringField()
    goal = m.StringField()
    done = m.ListField(m.IntField())
    meta = {"indexes": [{"fields": ["user_id", "day", "goal"], "unique": True}]}


menus = {
    "bulk": [
        "Banana oats with peanut butter",
        "Chicken rice bowl with avocado",
        "Dates, almonds and milk",
        "Beef keema, roti and yogurt",
    ],
    "cut": [
        "Eggs, toast and tomatoes",
        "Grilled chicken and chickpea salad",
        "Plain yogurt with berries",
        "Fish, vegetables and rice",
    ],
    "maintain": [
        "Oats, apple and yogurt",
        "Chicken, roti and cucumber salad",
        "Fruit and nuts",
        "Dal, rice and vegetables",
    ],
}


def meals(uid, p, toggle=None):
    if not p:
        return {}
    q = Checklist.objects(
        user_id=uid, day=timezone.localdate().isoformat(), goal=p["goal"]
    )
    current = q.first()
    done = current.done if current else []
    if toggle is not None:
        action = "pull__done" if toggle in done else "add_to_set__done"
        q.update_one(upsert=True, **{action: toggle})
        done = q.first().done
    rows = []
    totals = dict(kcal=p["calories"], **p["macros"])
    for i, (name, share) in enumerate(zip(menus[p["goal"]], [0.25, 0.35, 0.1, 0.3])):
        targets = {
            k: round(v * share) if i < 3 else v - sum(r[k] for r in rows)
            for k, v in totals.items()
        }
        rows.append(dict(name=name, done=i in done, **targets))
    return dict(
        meals=rows, completed={k: sum(r[k] for r in rows if r["done"]) for k in totals}
    )
