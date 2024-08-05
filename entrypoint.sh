#!/bin/bash

if [ "$1" = "api-service" ]; then
  exec gunicorn -b 0.0.0.0:8000 open_transit_data.wsgi:application --error-logfile - --access-logfile - ${@:2}
else
  echo "Invalid command, please use one of: api-service"
  exit 1
fi