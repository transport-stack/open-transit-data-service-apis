from django.urls import reverse
from django.conf import settings
from rest_framework import status
from rest_framework.test import APITestCase
from unittest.mock import patch, MagicMock

# Ensure a dummy API_KEY is available in settings for tests if not set in test environment
if not hasattr(settings, 'API_KEY'):
    settings.API_KEY = 'test_api_key_for_django_tests'
if not hasattr(settings, 'AWS_BUCKET_NAME'): # Ensure AWS settings are present for S3 client init
    settings.AWS_BUCKET_NAME = 'test-bucket'
    settings.AWS_APP_DIR = 'test-app-dir'
    settings.AWS_REGION_NAME = 'us-east-1'
    settings.AWS_ACCESS_KEY_ID = 'test_access_key'
    settings.AWS_SECRET_ACCESS_KEY = 'test_secret_key'


class HealthCheckTests(APITestCase):
    def test_healthcheck(self):
        """
        Ensure the healthcheck endpoint returns a 200 OK response.
        """
        url = reverse('healthcheck') # Assuming 'healthcheck' is the name in project urls.py
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.content.decode(), "OK")

class SwaggerUITests(APITestCase):
    def test_swagger_ui_loads(self):
        """
        Ensure the Swagger UI page loads correctly.
        """
        # Path from project urls.py: path(f"{prefix}/schema/swagger-ui/", ...)
        url = '/api/v1/schema/swagger-ui/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(b'<div id="swagger-ui"></div>', response.content) # Check for the Swagger UI container

class GetFileAPITests(APITestCase):
    def setUp(self):
        self.get_file_url = reverse('get-file') # Name from main/urls.py
        self.valid_api_key = settings.API_KEY
        self.invalid_api_key = 'invalidkey123'

    def test_get_file_no_api_key(self):
        response = self.client.get(self.get_file_url, {'agency': 'test_agency', 'category': 'test_category'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn('Invalid API key', response.json().get('error', ''))

    def test_get_file_invalid_api_key(self):
        response = self.client.get(
            self.get_file_url,
            {'agency': 'test_agency', 'category': 'test_category'},
            HTTP_X_API_KEY=self.invalid_api_key
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn('Invalid API key', response.json().get('error', ''))

    def test_get_file_missing_agency_param(self):
        response = self.client.get(
            self.get_file_url,
            {'category': 'test_category'}, # Missing agency
            HTTP_X_API_KEY=self.valid_api_key
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        json_response = response.json()
        self.assertIn('agency', json_response) # Check that 'agency' key exists
        self.assertIn('This field is required.', json_response['agency'][0]) # Check the error message

    def test_get_file_missing_category_param(self):
        response = self.client.get(
            self.get_file_url,
            {'agency': 'test_agency'}, # Missing category
            HTTP_X_API_KEY=self.valid_api_key
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        json_response = response.json()
        self.assertIn('category', json_response) # Check that 'category' key exists for the error
        self.assertIn('This field is required.', json_response['category'][0]) # Check DRF default error message


    @patch('main.views.get_s3_file.boto3.client')
    @patch('main.views.get_s3_file.cache')
    def test_get_file_success_latest(self, mock_cache, mock_boto_client):
        """
        Test successful retrieval of the latest file for an agency/category.
        Mocks S3 and cache.
        """
        mock_cache.get.return_value = None # Ensure cache miss

        mock_s3_instance = MagicMock()
        mock_boto_client.return_value = mock_s3_instance

        # Mock S3 list_objects_v2 response for finding the latest file
        mock_s3_instance.list_objects_v2.return_value = {
            'Contents': [
                {'Key': f'{settings.AWS_APP_DIR}/test_agency/test_category/old_file.txt', 'LastModified': '2023-01-01T00:00:00Z'},
                {'Key': f'{settings.AWS_APP_DIR}/test_agency/test_category/latest_file.txt', 'LastModified': '2023-01-02T00:00:00Z'}
            ]
        }
        # Mock S3 get_object response
        mock_file_content = b"This is a test file."
        mock_s3_instance.get_object.return_value = {
            'Body': MagicMock(read=MagicMock(return_value=mock_file_content)),
            'ContentType': 'text/plain'
        }
        mock_cache.set = MagicMock() # Mock cache.set

        response = self.client.get(
            self.get_file_url,
            {'agency': 'test_agency', 'category': 'test_category'},
            HTTP_X_API_KEY=self.valid_api_key
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.content, mock_file_content)
        self.assertIn('attachment; filename="latest_file.txt"', response['Content-Disposition'])
        mock_s3_instance.list_objects_v2.assert_called_once()
        mock_s3_instance.get_object.assert_called_once_with(
            Bucket=settings.AWS_BUCKET_NAME,
            Key=f'{settings.AWS_APP_DIR}/test_agency/test_category/latest_file.txt'
        )
        # Check if cache.set was called
        cache_key_expected_part = "test_agency-test_category-latest-content"
        args, kwargs = mock_cache.set.call_args
        self.assertIn(cache_key_expected_part, args[0]) # args[0] is the cache key
        self.assertEqual(args[1]['content'], mock_file_content) # args[1] is the value
        self.assertIn('timeout', kwargs)


class ListFoldersAPITests(APITestCase):
    def setUp(self):
        self.list_folders_url = reverse('list-files') # Name from main/urls.py
        self.valid_api_key = settings.API_KEY
        self.invalid_api_key = 'invalidkey123'

    def test_list_folders_no_api_key(self):
        response = self.client.get(self.list_folders_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_list_folders_invalid_api_key(self):
        response = self.client.get(self.list_folders_url, HTTP_X_API_KEY=self.invalid_api_key)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @patch('main.views.get_s3_file.boto3.client')
    @patch('main.views.get_s3_file.cache')
    def test_list_folders_success_list_agencies(self, mock_cache, mock_boto_client):
        """ Test successful listing of agencies (top-level folders). Mocks S3. """
        mock_cache.get.return_value = None # Cache miss

        mock_s3_instance = MagicMock()
        mock_boto_client.return_value = mock_s3_instance
        mock_s3_instance.list_objects_v2.return_value = {
            'CommonPrefixes': [
                {'Prefix': f'{settings.AWS_APP_DIR}/agency1/'},
                {'Prefix': f'{settings.AWS_APP_DIR}/agency2/'},
            ]
        }
        mock_cache.set = MagicMock()

        response = self.client.get(self.list_folders_url, HTTP_X_API_KEY=self.valid_api_key)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected_data = {
            "datasets": [
                {"name": "agency1", "categories": []}, # Simplified, actual view logic might differ for sub-listing
                {"name": "agency2", "categories": []}
            ]
        }
        # Expecting a dictionary with a 'datasets' key based on schema example
        json_response = response.json()
        self.assertIsInstance(json_response, dict)
        self.assertIn('datasets', json_response)
        datasets_list = json_response['datasets']
        self.assertIsInstance(datasets_list, list)
        self.assertTrue(len(datasets_list) >= 2, f"Expected at least 2 datasets, got {len(datasets_list)}: {datasets_list}")
        self.assertIn("agency1", datasets_list[0]['name'])
        self.assertIn("agency2", datasets_list[1]['name'])
        mock_s3_instance.list_objects_v2.assert_called_once_with(
            Bucket=settings.AWS_BUCKET_NAME,
            Prefix=f"{settings.AWS_APP_DIR}/",
            Delimiter='/'
        )
        cache_key_expected = f"list-folders-{settings.AWS_APP_DIR}" # Corrected based on view logic
        args, kwargs = mock_cache.set.call_args
        self.assertEqual(args[0], cache_key_expected)
