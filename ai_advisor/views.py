# ai_advisor/views.py
"""
Vistas del Asesor Financiero IA.

- chat_message: endpoint AJAX que recibe un mensaje y devuelve la respuesta del asesor
- refresh_alerts: endpoint AJAX que invalida el cache y devuelve alertas nuevas
"""

import json
import logging

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from core.ratelimit import is_rate_limited

from .services import get_chat_response, get_ai_alerts, invalidate_ai_alerts_cache

logger = logging.getLogger(__name__)

SESSION_HISTORY_KEY = "ai_chat_history"


@login_required
@require_POST
def chat_message(request):
    """
    Endpoint AJAX para el chat financiero.

    Request body (JSON): { "message": "texto del usuario" }
    Response (JSON):     { "reply": "respuesta del asesor" }
    """
    # Rate limiting: 20 mensajes por hora por usuario (llamadas a la API de Anthropic son costosas)
    if is_rate_limited(request, key="user", rate="20/h", group="ai_chat"):
        return JsonResponse({"error": "Has enviado demasiados mensajes. Espera un momento."}, status=429)

    try:
        body = json.loads(request.body)
        user_message = body.get("message", "").strip()

        if not user_message:
            return JsonResponse({"error": "Mensaje vacío."}, status=400)

        if len(user_message) > 1000:
            return JsonResponse({"error": "Mensaje demasiado largo (máx 1000 caracteres)."}, status=400)

        # Obtener historial de la sesión
        history = request.session.get(SESSION_HISTORY_KEY, [])

        # Obtener respuesta del asesor
        reply = get_chat_response(request.user, user_message, history)

        # Actualizar historial en sesión
        history.append({"role": "user",      "content": user_message})
        history.append({"role": "assistant",  "content": reply})

        # Limitar a los últimos 20 mensajes (10 intercambios)
        if len(history) > 20:
            history = history[-20:]

        request.session[SESSION_HISTORY_KEY] = history
        request.session.modified = True

        return JsonResponse({"reply": reply})

    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON inválido."}, status=400)

    except Exception as e:
        logger.error("Error en vista chat_message para usuario %s: %s", request.user.id, e, exc_info=True)
        return JsonResponse({"error": "Error interno del servidor."}, status=500)


@login_required
@require_POST
def refresh_alerts(request):
    """
    Endpoint AJAX que invalida el cache y devuelve alertas frescas.
    Response (JSON): { "alerts": [...] }
    """
    try:
        invalidate_ai_alerts_cache(request.user)
        alerts = get_ai_alerts(request.user)
        return JsonResponse({"alerts": alerts})
    except Exception as e:
        logger.error("Error en refresh_alerts para usuario %s: %s", request.user.id, e, exc_info=True)
        return JsonResponse({"error": "Error al actualizar alertas."}, status=500)


@login_required
def load_alerts(request):
    """
    Endpoint AJAX (GET) para carga inicial asíncrona de alertas en el dashboard.
    Response (JSON): { "alerts": [...] }
    """
    try:
        alerts = get_ai_alerts(request.user)
        return JsonResponse({"alerts": alerts})
    except Exception as e:
        logger.error("Error en load_alerts para usuario %s: %s", request.user.id, e, exc_info=True)
        return JsonResponse({"alerts": []})


@login_required
def clear_chat_history(request):
    """Limpia el historial del chat de la sesión actual."""
    if SESSION_HISTORY_KEY in request.session:
        del request.session[SESSION_HISTORY_KEY]
        request.session.modified = True
    return JsonResponse({"ok": True})
