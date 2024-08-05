from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from .views.get_s3_file import GetFileViewSet, ListFoldersViewSet

urlpatterns = [
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('get-file', GetFileViewSet.as_view(), name='get-file'),
    path('list', ListFoldersViewSet.as_view(), name='list-files'),
]
