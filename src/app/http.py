import json
from functools import wraps

from django.core.exceptions import RequestDataTooBig
from django.http import HttpResponseBase, JsonResponse

from .local_profile import resolve_learner


class ApiError(Exception):
    def __init__(self, message, status=400, **details):
        super().__init__(message)
        self.status = status
        self.details = details


def endpoint(*methods):
    def decorate(view):
        @wraps(view)
        def handle(request, *args, **kwargs):
            if request.method not in methods:
                response = JsonResponse({"error": "This method is unavailable."}, status=405)
                response["Allow"] = ", ".join(methods)
                return response
            try:
                request.user = resolve_learner(request)
                expected = request.headers.get("X-Stack-Atlas-Profile")
                if request.method not in ("GET", "HEAD") and expected and expected != str(request.user.pk):
                    raise ApiError("The local profile changed in another tab. Reload before saving.", 409)
                result = view(request, *args, **kwargs)
            except ApiError as exc:
                result = JsonResponse({"error": str(exc), **exc.details}, status=exc.status)
            except RequestDataTooBig:
                result = JsonResponse({"error": "The request is too large."}, status=413)
            response = result if isinstance(result, HttpResponseBase) else JsonResponse(result)
            response["Cache-Control"] = "no-store"
            return response
        return handle
    return decorate


def body(request):
    if request.content_type != "application/json":
        raise ApiError("Send the request as JSON.", 415)
    try:
        payload = json.loads(request.body)
    except (UnicodeError, ValueError):
        raise ApiError("The request contains invalid JSON.") from None
    if not isinstance(payload, dict):
        raise ApiError("Send a JSON object.")
    return payload


def source_code(payload):
    code = payload.get("code")
    if not isinstance(code, str):
        raise ApiError("Provide the exercise code as text.")
    try:
        encoded = code.encode("utf-8")
    except UnicodeError:
        raise ApiError("The code contains invalid text.") from None
    if len(encoded) > 64 * 1024 or "\x00" in code:
        raise ApiError("Code must fit in 64 KiB and contain valid text.")
    return code
