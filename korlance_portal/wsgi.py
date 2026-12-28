"""
WSGI config for korlance_portal project.

It exposes the WSGI callable as a module-level variable named ``application``.
Includes automatic self-healing database initialization and seeding for cloud deployment.
"""

import os
import sys

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'korlance_portal.settings')

application = get_wsgi_application()

# Automated deployment database self-healing check
try:
    from django.core.management import call_command
    from django.db import connection

    tables = connection.introspection.table_names()
    if 'django_session' not in tables or 'core_systemsetting' not in tables:
        print("[DEPLOYMENT] Running initial database migrations...", flush=True)
        call_command('migrate', interactive=False)
        print("[DEPLOYMENT] Database migrations completed.", flush=True)

    from domains.models import Domain
    if Domain.objects.count() == 0:
        print("[DEPLOYMENT] Populating questions, domains, and admin user...", flush=True)
        from seed_full_database import seed_all
        seed_all()
        print("[DEPLOYMENT] Database seeded successfully.", flush=True)
except Exception as e:
    print(f"[DEPLOYMENT NOTICE] Startup verification: {e}", file=sys.stderr, flush=True)
