from django.http import JsonResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter
from django.conf import settings
from functools import wraps
from django.utils.decorators import method_decorator


def check_api_key(view_func):
    @wraps(view_func)
    def _decorator(request, *args, **kwargs):
        api_key = request.META.get("HTTP_X_API_KEY", None)
        if api_key != settings.API_KEY:
            return JsonResponse({"error": "Invalid API key"}, status=403)
        return view_func(request, *args, **kwargs)
    return _decorator


def check_api_key_decorator():
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            request = args[0]
            api_key = request.META.get("HTTP_X_API_KEY", None)
            if api_key != settings.API_KEY:
                return JsonResponse({"error": "Invalid API key"}, status=403)
            return view(*args, **kwargs)
        return wrapped_view
    return method_decorator(decorator)


X_API_KEY_PARAMETERS = [
    OpenApiParameter(
        name="x-api-key",
        description="API key",
        required=True,
        type=OpenApiTypes.STR,
        location=OpenApiParameter.HEADER,
    )
]