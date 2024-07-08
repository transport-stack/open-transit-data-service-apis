from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views.get_s3_file import GetFileViewSet

router = DefaultRouter()
router.register(r'get-file', GetFileViewSet, basename='get-file')

urlpatterns = [
    path('', include(router.urls)),
]
