import boto3
from django.conf import settings
from django.core.cache import cache
from django.http import Http404, HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample, OpenApiResponse
from rest_framework import mixins, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.serializers import Serializer, CharField
from main.constants import NoneSerializer, FileRequestSerializer
from main.decorators import X_API_KEY_PARAMETERS


class GetFileViewSet(APIView):
    serializer_class = FileRequestSerializer

    @extend_schema(
        tags=['Open_transit_data'],
        parameters=[
            *X_API_KEY_PARAMETERS,
            OpenApiParameter(
                name='name',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description='File name Example',
                required=True,
                examples=[
                    OpenApiExample(
                        "File name Example",
                        summary="Example name",
                        value="dmrc-gtfs",
                    )
                ]
            ),
            OpenApiParameter(
                name='version',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description='File version',
                required=False,
                examples=[
                    OpenApiExample(
                        "Version Example",
                        summary="Example Version",
                        value="v1",
                    )
                ]
            ),
        ],
        responses={
            200: OpenApiResponse(
                description="Successful estimate", response=NoneSerializer
            )
        },
    )
    def get(self, request):
        # Validate the request data using the serializer
        serializer = self.serializer_class(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        name = serializer.validated_data.get('name')
        version = serializer.validated_data.get('version')

        if not name:
            return Response({"detail": "Missing 'name' parameter"}, status=status.HTTP_400_BAD_REQUEST)

        # Create a cache key based on the name and version
        cache_key = f"{name}-{version or 'latest'}-content"
        cached_content = cache.get(cache_key)

        if cached_content:
            return self._create_file_response(cached_content, name, version)

        s3_client = boto3.client(
            's3',
            region_name=settings.AWS_REGION_NAME,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
        )

        if not version:
            # Find the latest file
            prefix = f"{name}-"
            response = s3_client.list_objects_v2(Bucket=settings.AWS_BUCKET_NAME, Prefix=prefix, MaxKeys=10)
            if 'Contents' not in response:
                raise Http404("No files found")

            latest_file = max(response['Contents'], key=lambda x: x['LastModified'])
            file_key = latest_file['Key']
        else:
            file_key = f"{name}-{version}.zip"

        try:
            file_obj = s3_client.get_object(Bucket=settings.AWS_BUCKET_NAME, Key=file_key)
            file_content = file_obj['Body'].read()

            # Cache the file content for a short period (e.g., 10 minutes)
            cache.set(cache_key, file_content, timeout=600)

            return self._create_file_response(file_content, name, version)
        except s3_client.exceptions.NoSuchKey:
            return Response("File not found", status=status.HTTP_400_BAD_REQUEST)

    def _create_file_response(self, file_content, name, version):
        file_key = f"{name}-{version}.zip" if version else f"{name}-latest.zip"
        response = HttpResponse(file_content, content_type='application/zip')
        response['Content-Disposition'] = f'attachment; filename="{file_key}"'
        return response
