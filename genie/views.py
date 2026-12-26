from django.shortcuts import render

# Create your views here.
import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, StreamingHttpResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from commerce import services
from .agent import run_turn
from .models import Chat


@login_required
@ensure_csrf_cookie
def page(request):
    return render(request, "genie/chat.html")


@login_required
def cart(request):
    _, items, total = services.cart(request.user)
    return JsonResponse({"items": items, "total": total})


@login_required
@require_POST
async def send(request):
    user = await request.auser()
    try:
        text = str(json.loads(request.body)["text"]).strip()[:1000]
    except (ValueError, KeyError, TypeError):
        return JsonResponse({"error": "send JSON like {\"text\": \"...\"}"}, status=400)
    if not text:
        return JsonResponse({"error": "empty message"}, status=400)
    chat, _ = await Chat.objects.aget_or_create(user=user)

    async def events():
        try:
            async for event in run_turn(user, chat, text):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception:
            yield 'data: {"type": "error", "text": "Something went wrong. Please try again."}\n\n'

    response = StreamingHttpResponse(events(), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response


@login_required
@require_POST
def reset(request):
    Chat.objects.filter(user=request.user).delete()
    return JsonResponse({"ok": True})