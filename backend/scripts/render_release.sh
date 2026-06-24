#!/usr/bin/env bash
# Render pre-deploy release step (runs once per deploy, with DB access).
set -o errexit

# 1) pgvector must exist BEFORE migrating the vector columns. No migration
#    enables it, so do it here. Requires the DB role to allow CREATE EXTENSION
#    (true on Neon, Supabase and Render Postgres).
python manage.py shell -c "from django.db import connection; connection.cursor().execute('CREATE EXTENSION IF NOT EXISTS vector'); print('pgvector ready')"

# 2) Apply migrations.
python manage.py migrate --noinput

# 3) Offline embeddings so semantic matching works without an ML worker.
#    Idempotent (skips rows that already have a vector); never blocks deploy.
python manage.py backfill_embeddings || true
