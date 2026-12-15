from rest_framework.decorators import api_view
from rest_framework.exceptions import MethodNotAllowed, ValidationError
from rest_framework.response import Response

from apps.dashboard.common import filters, owned, payload, validated

from .services import session_data, stats, workout_page
from .tracker import Entry, Session, Workout, record


@api_view(["GET", "POST", "PATCH", "DELETE"])
def workouts(request, key=None):
    uid = request.user.pk
    log = owned(Workout, uid, key) if key else None
    if request.method == "GET":
        data = (
            dict(results=[session_data(log)])
            if key
            else workout_page(uid, filters(request))
        )
        stats(uid, data["results"])
        return Response(data["results"][0] if key else data)
    if key and request.method == "DELETE":
        log.delete()
        return Response(status=204)
    if request.method != ("PATCH" if key else "POST"):
        raise MethodNotAllowed(request.method)
    if not isinstance(request.data, dict) or not request.data:
        raise ValidationError("Provide a session object.")
    values = request.data.copy()
    initial = session_data(log) if key else {}
    rows = values.pop("exercises", initial.get("exercises"))
    if not isinstance(rows, list) or not 1 <= len(rows) <= 20:
        raise ValidationError("Supply 1 to 20 exercise rows.")
    if values:
        payload(values, Session.base_fields)
    session = validated(Session({**initial, **values}))
    entries = [
        validated(Entry({"group": "Full body", **payload(row, Entry.base_fields)}))
        for row in rows
    ]
    result = record(uid, session, entries, log)
    if not result:
        return Response(status=404)
    data = session_data(log.reload() if key else result)
    stats(uid, [data])
    return Response(data, status=200 if key else 201)
