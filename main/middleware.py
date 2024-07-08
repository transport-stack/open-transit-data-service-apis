
from django.http import JsonResponse

from open_transit_data import settings


class ApiKeyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        api_key = request.headers.get('x-api-key')
        if api_key != settings.API_KEY:
            return JsonResponse({'error': 'Forbidden'}, status=403)
        return self.get_response(request)
