import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction


class Command(BaseCommand):
    help = "Create the first Render admin from private bootstrap environment values."

    def handle(self, *args, **options):
        email = os.environ.get("BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
        password = os.environ.get("BOOTSTRAP_ADMIN_PASSWORD", "")
        if not email or not password:
            raise CommandError("Both bootstrap admin environment values are required.")

        User = get_user_model()
        if User.objects.filter(email__iexact=email).exists():
            return

        user = User(username=email, email=email, is_staff=True, is_superuser=True)
        try:
            validate_password(password, user)
            user.set_password(password)
            with transaction.atomic():
                user.save()
        except IntegrityError as exc:
            # A concurrent build may have created the same initial account.
            if not User.objects.filter(email__iexact=email).exists():
                raise CommandError("Could not create the initial admin account.") from exc

        self.stdout.write("Initial admin is ready.")
