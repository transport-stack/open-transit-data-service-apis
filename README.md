# Open Transit Data Service

## 1. Project Overview

The Open Transit Data Service is a Django-based API designed to provide access to transit-related data files. These files are primarily stored in an AWS S3 bucket. The service uses an API key for client authentication and leverages Redis for caching frequently accessed data to improve performance. It also includes Swagger/OpenAPI documentation for easy API exploration and integration.

Key Features:

- Secure API access using API keys.
- Fetches data files (e.g., datasets for specific agencies, categories) from AWS S3.
- Lists available datasets/folders from S3.
- Caches S3 file content using Redis.
- Provides API documentation via Swagger UI.
- Includes a health check endpoint.

## 2. Development Environment Setup

Follow these steps to set up your local development environment:

### Step 2.1: Clone the Project

Clone the repository to your local machine:

```bash
git clone https://gitlab.com/transport-stack/open-transit-data-service-apis.git open_transit_data
cd open_transit_data
```

### Step 2.2: Set Up Virtual Environment and Install Dependencies

It's recommended to use a virtual environment:

```bash
python -m venv venv
source venv/bin/activate  # On Windows use `venv\Scripts\activate`
```

Install the required Python packages:

```bash
pip install -r requirements.txt
```

### Step 2.3: Configure Environment Variables

The project uses a `.env` file to manage environment variables. Copy the sample file and populate it with your credentials and settings:

```bash
cp .env.sample .env
```

Open the `.env` file and configure the following variables:

- `SECRET_KEY`: A strong, unique secret key for Django. A default insecure one is provided for development; **change this for production**.
- `DEBUG`: Set to `True` for development, `False` for production.
- `ALLOWED_HOSTS`: Comma-separated list of hosts/domains the site can serve. For development, `localhost,127.0.0.1` is usually sufficient.
- `API_KEY`: The API key required to access the protected API endpoints. Generate a secure key.
- `AWS_REGION_NAME`: The AWS region where your S3 bucket is located (e.g., `us-east-1`).
- `AWS_ACCESS_KEY_ID`: Your AWS access key ID.
- `AWS_SECRET_ACCESS_KEY`: Your AWS secret access key.
- `AWS_BUCKET_NAME`: The name of the S3 bucket storing the transit data.
- `AWS_APP_DIR`: The base directory/prefix within the S3 bucket where the application's data is stored (e.g., `data/transit`).
- `REDIS_HOST`: The connection URL for your Redis server (e.g., `redis://localhost:6379/0`).

**Example `.env` structure:**

```env
SECRET_KEY='your_strong_secret_key_here'
DEBUG=True
ALLOWED_HOSTS='localhost,127.0.0.1'

API_KEY='your_api_key_here'

AWS_REGION_NAME='your_aws_region'
AWS_ACCESS_KEY_ID='your_aws_access_key_id'
AWS_SECRET_ACCESS_KEY='your_aws_secret_access_key'
AWS_BUCKET_NAME='your_s3_bucket_name'
AWS_APP_DIR='your_s3_app_directory_prefix'

REDIS_HOST='redis://localhost:6379/0'
```

**Note:** For AWS credentials, ensure the associated IAM user has appropriate permissions (e.g., `s3:GetObject`, `s3:ListBucket`) for the specified bucket and prefix.

### Step 2.4: Run Database Migrations

Apply database migrations (the project uses SQLite by default):

```bash
python manage.py migrate
```

### Step 2.5: Create Superuser (Optional)

To access the Django admin interface:

```bash
python manage.py createsuperuser
```

Follow the prompts to create an administrator account.

### Step 2.6: Install and Start Redis

Redis is used for caching. If you don't have Redis installed, follow the [official Redis installation guide](https://redis.io/docs/latest/operate/oss_and_stack/install/install-redis/).

Once installed, start the Redis server (the command might vary based on your OS and installation method):

```bash
redis-server
```

## 3. Running the Development Server

Once all setup steps are complete, start the Django development server:

```bash
python manage.py runserver <port (optional, defaults to 8000)>
```

Example: `python manage.py runserver 8001`

The application will be accessible at `http://127.0.0.1:<port>/`.

## 4. API Endpoints and Usage

All API endpoints are prefixed with `/api/v1/`. An `X-API-KEY` header with a valid API key (as set in your `.env` file) is required for most endpoints.

### 4.1. Health Check

- **Endpoint:** `/healthcheck`
- **Method:** `GET`
- **Description:** A simple endpoint to check if the service is running. Returns "OK" with a 200 status.
- **Authentication:** Not required.

### 4.2. API Documentation (Swagger UI)

- **Endpoint:** `/api/v1/schema/swagger-ui/`
- **Method:** `GET`
- **Description:** Provides an interactive Swagger UI for exploring and testing API endpoints.
- **Authentication:** Not required for accessing the UI itself, but testing endpoints via Swagger will require the `X-API-KEY` header.

### 4.3. Get File

- **Endpoint:** `/api/v1/get-file`
- **Method:** `GET`
- **Description:** Fetches a specific data file from S3 or the latest file if `filename` is not provided.
- **Authentication:** Requires `X-API-KEY` header.

**Query Parameters:**

- `agency` (string, required): Name of the agency (e.g., `dmrc`).
- `category` (string, required): Category of the dataset (e.g., `parking_locations`).
- `filename` (string, optional): Specific filename. If omitted, the latest file in the `agency/category` path is returned.

**Example Request:**

```http
GET /api/v1/get-file?agency=dmrc&category=station_details
Header: X-API-KEY: your_api_key_here
```

### 4.4. List Folders/Files

- **Endpoint:** `/api/v1/list`
- **Method:** `GET`
- **Description:** Lists available agencies, categories, or files within the S3 bucket under the configured `AWS_APP_DIR`.
- **Authentication:** Requires `X-API-KEY` header.

**Query Parameters:**

- `agency` (string, optional): If provided, lists categories/files under this agency.
- `category` (string, optional): If provided along with `agency`, lists files under this specific category. Requires `agency` to be also present.

**Example Request:**

```http
GET /api/v1/list?agency=dmrc
Header: X-API-KEY: your_api_key_here
```

## 5. Running Tests

To run the test suite (see `main/tests.py`):

```bash
python manage.py test main
```

Ensure your `.env` file is configured, especially with a dummy `API_KEY` if tests rely on it, and that Redis is running, as some tests might interact with caching or settings dependent on these. For tests involving S3, they may be mocked or require a test S3 setup.
