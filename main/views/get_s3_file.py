import mimetypes
import os
from collections import defaultdict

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
from main.decorators import X_API_KEY_PARAMETERS, check_api_key, check_api_key_decorator


class GetFileViewSet(APIView):
    serializer_class = FileRequestSerializer

    @extend_schema(
        tags=['Open_transit_data'],
        parameters=[
            *X_API_KEY_PARAMETERS,
            OpenApiParameter(
                name='agency',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description='Name of the agency whose data is being requested',
                required=True,
                examples=[
                    OpenApiExample(
                        "Agency Example",
                        summary="Example Agency",
                        value="dmrc",
                    )
                ]
            ),
            OpenApiParameter(
                name='category',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description='category of the dataset',
                required=False,
                examples=[
                    OpenApiExample(
                        "Category Example",
                        summary="Example Category",
                        value="parking_locations",
                    )
                ]
            ),
            OpenApiParameter(
                name='filename',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description='filename of the dataset',
                required=False,
                examples=[
                    OpenApiExample(
                        "Filename Example",
                        summary="Example Filename",
                        value="dmrc_station_details_with_parking.xlsx",
                    )
                ]
            )
        ],
        responses={
            200: OpenApiResponse(
                description="Successfully Fetched File", response=NoneSerializer
            )
        },
    )
    @check_api_key_decorator()
    def get(self, request):
        # Validate the request data using the serializer
        serializer = self.serializer_class(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        agency = serializer.validated_data.get('agency')
        category = serializer.validated_data.get('category')
        filename = serializer.validated_data.get('filename')

        if not agency:
            return Response({"detail": "Missing 'agency' parameter"}, status=status.HTTP_400_BAD_REQUEST)
        if not category:
            return Response({"detail": "Missing 'category' parameter"}, status=status.HTTP_400_BAD_REQUEST)

        # Create a cache key based on the name and version
        cache_key = f"{agency}-{category}-{filename or 'latest'}-content"
        cached_content = cache.get(cache_key)

        if cached_content:
            # Retrieve both the file content and the filename from the cached data
            file_content = cached_content['content']
            file_key = cached_content['file_key']
            return self._create_file_response(file_content, file_key)

        s3_client = boto3.client(
            's3',
            region_name=settings.AWS_REGION_NAME,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
        )

        prefix = f"{settings.AWS_APP_DIR}/{agency}/{category}"
        if not filename:
            # Find the latest file
            response = s3_client.list_objects_v2(Bucket=settings.AWS_BUCKET_NAME, Prefix=prefix, MaxKeys=10)
            if 'Contents' not in response:
                raise Http404("No files found")

            latest_file = max(response['Contents'], key=lambda x: x['LastModified'])
            file_key = latest_file['Key']
        else:
            file_key = f"{prefix}/{filename}"

        try:
            file_obj = s3_client.get_object(Bucket=settings.AWS_BUCKET_NAME, Key=file_key)
            file_content = file_obj['Body'].read()

            # Cache both the file content and the filename (or file_key)
            cache.set(cache_key, {'content': file_content, 'file_key': file_key}, timeout=600)

            return self._create_file_response(file_content, file_key)
        except s3_client.exceptions.NoSuchKey:
            return Response("File not found", status=status.HTTP_400_BAD_REQUEST)

    def _create_file_response(self, file_content, file_key):
        # Use mimetypes to guess the content type based on the file extension
        content_type = mimetypes.guess_type(file_key)[0] or 'application/octet-stream'

        # Set the filename for the response
        response_filename = file_key.split('/')[-1]  # Extract the filename from the S3 key

        # Create the response
        response = HttpResponse(file_content, content_type=content_type)
        response['Content-Disposition'] = f'attachment; filename="{response_filename}"'
        return response


class ListFoldersViewSet(APIView):
    @extend_schema(
        tags=['Open_transit_data'],
        parameters=[
            *X_API_KEY_PARAMETERS,
            OpenApiParameter(
                name='agency',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description='Name of the agency whose data is being requested',
                required=False,
            ),
            OpenApiParameter(
                name='category',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description='Category of the dataset',
                required=False,
            )
        ],
        responses={
            200: OpenApiResponse(
                description="List of folders and versions",
                examples=[
                    OpenApiExample(
                        "Folders and Versions Example",
                        summary="Example response",
                        value={
                            "datasets": [
                                {
                                    "name": "delhi-buses",
                                    "versions": [
                                        {
                                            "version": "v1",
                                            "last_modified": "2024-07-31T12:34:56.000Z"
                                        }
                                    ]
                                },
                                {
                                    "name": "dmrc",
                                    "versions": [
                                        {
                                            "version": "v1",
                                            "last_modified": "2024-07-31T12:34:56.000Z"
                                        }
                                    ]
                                },
                                {
                                    "name": "ncrtc",
                                    "versions": [
                                        {
                                            "version": "v1",
                                            "last_modified": "2024-07-31T12:34:56.000Z"
                                        }
                                    ]
                                }
                            ]
                        }
                    )
                ]
            )
        }
    )
    @check_api_key_decorator()
    def get(self, request):
        agency_param = request.query_params.get('agency')
        category_param = request.query_params.get('category')

        # Construct cache key
        cache_key_parts = ['list-folders', settings.AWS_APP_DIR]
        if agency_param:
            cache_key_parts.append(agency_param)
        if category_param:
            cache_key_parts.append(category_param)
        cache_key = '-'.join(cache_key_parts)

        cached_data = cache.get(cache_key)
        if cached_data:
            return Response(cached_data, status=status.HTTP_200_OK)

        s3_client = boto3.client(
            's3',
            region_name=settings.AWS_REGION_NAME,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
        )

        base_s3_prefix = f"{settings.AWS_APP_DIR}/"
        current_s3_prefix = base_s3_prefix
        items_to_return = []

        try:
            if agency_param:
                current_s3_prefix += f'{agency_param}/'
                if category_param:
                    # Listing files in a specific agency/category
                    current_s3_prefix += f'{category_param}/'
                    s3_response = s3_client.list_objects_v2(Bucket=settings.AWS_BUCKET_NAME, Prefix=current_s3_prefix)
                    for obj_content in s3_response.get('Contents', []):
                        file_key = obj_content.get('Key')
                        if file_key and file_key != current_s3_prefix and file_key.split('/')[-1]: # Ensure not listing the folder itself
                            items_to_return.append({
                                "name": file_key.split('/')[-1],
                                "last_modified": obj_content.get('LastModified')
                            })
                else:
                    # Listing categories in a specific agency
                    s3_response = s3_client.list_objects_v2(Bucket=settings.AWS_BUCKET_NAME, Prefix=current_s3_prefix, Delimiter='/')
                    for common_prefix in s3_response.get('CommonPrefixes', []):
                        name = common_prefix.get('Prefix').replace(current_s3_prefix, '').strip('/')
                        if name:
                            items_to_return.append({"name": name})
            else:
                # Listing agencies (no agency_param provided)
                s3_response = s3_client.list_objects_v2(Bucket=settings.AWS_BUCKET_NAME, Prefix=base_s3_prefix, Delimiter='/')
                for common_prefix in s3_response.get('CommonPrefixes', []):
                    name = common_prefix.get('Prefix').replace(base_s3_prefix, '').strip('/')
                    if name:
                        items_to_return.append({"name": name})
            
            response_data = {"datasets": items_to_return}
            cache.set(cache_key, response_data, timeout=600) # Cache for 10 minutes
            return Response(response_data, status=status.HTTP_200_OK)

        except s3_client.exceptions.NoSuchBucket:
            return Response({"detail": "Bucket not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            # import logging
            # logger = logging.getLogger(__name__)
            # logger.error(f"Error in ListFoldersViewSet: {e}", exc_info=True)
            return Response({"detail": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
