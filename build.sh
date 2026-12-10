#!/usr/bin/env bash
# Render build step: install, collect static files, migrate, make sure there is an admin.
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --no-input
# If DB_SCHEMA is set (sharing a database with another app), create that schema first.
python manage.py shell -c "
import os
from django.db import connection
schema = os.environ.get('DB_SCHEMA', '').strip()
if schema:
    with connection.cursor() as c:
        c.execute('CREATE SCHEMA IF NOT EXISTS \"%s\"' % schema)
    print('schema ready:', schema)
"
python manage.py migrate --no-input
python manage.py ensure_admin
