from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.exceptions import ParseError, UnsupportedMediaType
from rest_framework.response import Response

from apps.accounts.recovery import limited

from .services.ai_context_builder import build_context
from .services.gemini_service import generate


def unavailable():
    if not settings.GEMINI_API_KEY:
        return "AI Coach is currently unavailable. Configure the Gemini API key to enable it."
    if settings.GEMINI_MODEL.strip().removeprefix("models/") == "gemini-2.5-flash":
        return "Gemini 2.5 Flash is deprecated. Select an available model after reviewing Google pricing."
    return ""


def reply(message, status):
    return Response(
        dict(success=status == 200, reply=message, ai_available=status == 200),
        status=status,
    )


@api_view(["POST"])
def chat(request):
    try:
        data = request.data
    except (ParseError, UnsupportedMediaType):
        return reply("Send a JSON object.", 400)
    if (
        request.content_type.split(";")[0] != "application/json"
        or not isinstance(data, dict)
        or set(data) - {"message", "consent"}
    ):
        return reply("Expected a message and consent.", 400)
    message = data.get("message")
    if not isinstance(message, str) or not message.strip() or len(message) > 1000:
        return reply("Enter a question up to 1,000 characters.", 400)
    if unavailable():
        return reply(unavailable(), 503)
    if data.get("consent") is not True:
        return reply("Consent is required to share fitness records with Google.", 403)
    if limited("chat", request.user.pk):
        return reply("Please wait five minutes before trying again.", 429)
    context = build_context(request.user.pk, personalized=True)
    try:
        answer = generate(message, context)
    except Exception:
        return reply("The coach could not respond. Try again later.", 503)
    return reply(answer, 200)
