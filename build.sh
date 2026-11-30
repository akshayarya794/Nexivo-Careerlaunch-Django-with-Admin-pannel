#!/usr/bin/env bash
# Build script for production deployment (Render / Railway / Linux)
set -o errexit

echo "Installing production dependencies..."
pip install -r requirements.txt

echo "Collecting static files..."
python manage.py collectstatic --no-input

echo "Running database migrations..."
python manage.py migrate

echo "Build completed successfully!"
