"""One-time setup for cPanel hosting without a Terminal.

Run it from cPanel -> Setup Python App -> "Execute python script": cpanel_setup.py
It runs the database migrations, collects static files and, if the environment
variables ADMIN_EMAIL and ADMIN_PASSWORD are set on the Python App, creates the
admin account. Remove ADMIN_PASSWORD from the app's environment variables afterwards.
"""
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
os.chdir(BASE)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.core.management import call_command  # noqa: E402

print("1/3 Database migrate ...")
call_command("migrate", interactive=False)

print("2/3 Collect static files ...")
call_command("collectstatic", interactive=False, verbosity=0)

email = os.getenv("ADMIN_EMAIL", "").strip()
password = os.getenv("ADMIN_PASSWORD", "")
User = get_user_model()
if email and password:
    user = User.objects.filter(email__iexact=email).first()
    if user:
        user.is_staff = True
        user.is_superuser = True
        user.set_password(password)
        user.save()
        print(f"3/3 Admin updated: {email}")
    else:
        User.objects.create_superuser(email=email, password=password, full_name="Admin")
        print(f"3/3 Admin created: {email}")
else:
    print("3/3 Admin skipped (set ADMIN_EMAIL and ADMIN_PASSWORD on the Python App to create one)")

print("DONE - now press RESTART on the Python App page.")
