"""Create two demo staff users so you can try the permission system. Development only."""
import secrets

from django.core.management.base import BaseCommand, CommandError

from apps.accounts import services
from apps.accounts.models import User


class Command(BaseCommand):
    help = "Create demo users clerk1 (sales clerk, 5 receipts) and driver1 with random passwords."

    def handle(self, *args, **opts):
        admin = User.objects.filter(is_superuser=True, is_active=True).first()
        if admin is None:
            raise CommandError("Create an admin first:  python manage.py createsuperuser")
        for username, template in (("clerk1", "sales_clerk"), ("driver1", "driver")):
            if User.objects.filter(username=username).exists():
                self.stdout.write(f"{username} already exists, skipped")
                continue
            password = secrets.token_urlsafe(9)
            user = User.objects.create_user(username, password=password, first_name=username.capitalize())
            services.apply_template(admin, user, template)
            if username == "clerk1":
                # Receipts for the clerk count down: 5 issues, then the admin must grant again.
                services.grant(admin, user, "receipts.issue", uses=5)
            self.stdout.write(f"{username}  password: {password}")
