import boto3
from django.conf import settings
from django.core.cache import cache
from django.http import Http404
from rest_framework import mixins, status
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet


class GetFileViewSet(mixins.CreateModelMixin, GenericViewSet):

    def get(self, request):
        name = request.query_params.get('name')
        version = request.query_params.get('version')

        if not name:
            return Response({"detail": "Missing 'name' parameter"}, status=status.HTTP_400_BAD_REQUEST)

        # Create a cache key based on the name and version
        cache_key = f"{name}-{version or 'latest'}-url"
        cached_url = cache.get(cache_key)

        if cached_url:
            return Response({"file_url": cached_url}, status=status.HTTP_200_OK)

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
            s3_client.head_object(Bucket=settings.AWS_BUCKET_NAME, Key=file_key)
            file_url = s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': settings.AWS_BUCKET_NAME, 'Key': file_key},
                ExpiresIn=3600
            )

            # Cache the URL for a short period (e.g., 10 minutes)
            cache.set(cache_key, file_url, timeout=600)

            return Response({"file_url": file_url}, status=status.HTTP_200_OK)
        except s3_client.exceptions.NoSuchKey:
            return Response("File not found", status=status.HTTP_400_BAD_REQUEST)
