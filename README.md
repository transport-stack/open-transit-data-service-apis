# Initial setup of Open Transit data

## Step-1:
- Clone the project

``
git clone https://gitlab.com/chartrmobility/transport-stack/otd.git open_transit_data
``
## Step-2
- Setup virtual environment and install dependencies

``pip install -r requirements.txt``
- Copy `.env` file and ask the project maintainer for test aws credentials

`cp .env.sample .env`

- Run migrations and create superuser

`python manage.py migrate`

`python manage.py createsuperuser`

## Step-3
- Install and start redis server (Redis is being used for caching the fetched data)
- [Redis_installation_guide](https://redis.io/docs/latest/operate/oss_and_stack/install/install-redis/)
- Start redis server `redis-server`

## Step-4
- Run server and access the swagger doc

`python manage.py runserver <port (optional)>`

- Swagger doc would be at

`http://127.0.0.1:<your port>/api/v1/schema/swagger-ui/`

