#!/usr/bin/env bash
# Render build step (runs from rootDir = backend). Free-tier slim install.
set -o errexit

pip install --upgrade pip
pip install -r requirements/free.txt

# Build static assets for WhiteNoise to serve.
python manage.py collectstatic --noinput
