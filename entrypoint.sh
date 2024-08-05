#!/bin/bash

if [ "$1" = "api-service" ]; then
  exec python manage.py migrate
  exec gunicorn -b 0.0.0.0:8000 open_transit_data.wsgi:application --error-logfile - --workers 2 --worker-class gevent --worker-connections 100
else
  echo "Invalid command, please use one of: api-service"
  exit 1
fi