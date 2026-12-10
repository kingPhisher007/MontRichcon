"""Create the first admin from environment variables if no admin exists yet. Used by the Render build."""
import os

from django.core.management.base import BaseCommand

from apps.accounts.models import User


class Command(BaseCommand):
    help = "Create the admin named in DJANGO_ADMIN_USERNAME / DJANGO_ADMIN_PASSWORD when there is no admin yet."

    def handle(self, *args, **opts):
        if User.objects.filter(is_superuser=True).exists():
            self.stdout.write("An admin already exists, nothing to do.")
            return
        username = os.environ.get("DJANGO_ADMIN_USERNAME", "").strip()
        password = os.environ.get("DJANGO_ADMIN_PASSWORD", "")
        if not username or not password:
            self.stdout.write("No admin yet and DJANGO_ADMIN_USERNAME / DJANGO_ADMIN_PASSWORD are not set.")
            return
        User.objects.create_superuser(username, password=password)
        self.stdout.write(f"Created admin {username}.")
