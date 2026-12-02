import os

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand

from menu.models import MenuItem


class Command(BaseCommand):
    help = "First-deploy setup: load starter menu/tables (once) and create the owner login (once)."

    def handle(self, *args, **opts):
        User = get_user_model()

        # 1. Starter menu, tables and cafe settings - only when the menu is still empty
        if not MenuItem.objects.exists() and os.path.exists("initial_data.json"):
            call_command("loaddata", "initial_data.json")
            self.stdout.write("Loaded starter menu and tables.")

        # 2. Owner login from environment variables - only when no user exists yet
        name = os.environ.get("ADMIN_USERNAME")
        pwd = os.environ.get("ADMIN_PASSWORD")
        if name and pwd and not User.objects.exists():
            User.objects.create_superuser(username=name, password=pwd)
            self.stdout.write(f"Created owner login '{name}'.")