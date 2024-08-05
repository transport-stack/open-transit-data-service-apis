"""
URL configuration for open_transit_data project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from django.http import HttpResponse


def healthcheck_view(request):
    return HttpResponse("OK", content_type="text/plain", status=200)


prefix = "api/v1"
urlpatterns = [
    path("admin/", admin.site.urls),
    path(f"{prefix}/", include("main.urls")),
    path(f"healthcheck", healthcheck_view, name="healthcheck"),
]

urlpatterns += [
    path(f"{prefix}/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        f"{prefix}/schema/swagger-ui/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        f"{prefix}/schema/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]
