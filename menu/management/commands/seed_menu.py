from decimal import Decimal

from django.core.management.base import BaseCommand

from menu.models import Category, MenuItem

MENU = {
    "Hot Beverages": [("Tea", 15), ("Special Tea", 20), ("Filter Coffee", 25), ("Boost", 25), ("Horlicks", 25), ("Hot Milk", 20)],
    "Cold Beverages": [("Cold Coffee", 40), ("Special Cold Coffee", 60), ("Lemon Soda", 30), ("Masala Soda", 30), ("Mojito", 60), ("Mocktails", 70)],
    "Homemade Snacks": [("Bread Omelette", 35), ("Pav Bhaji", 60), ("Vada Pav", 25), ("French Fries", 50), ("Masala Maggi", 40), ("Cheese Maggi", 55)],
    "Additional Items": [("Bread Butter", 25), ("Bread Jam", 25), ("Veg Sandwich", 40), ("Cheese Sandwich", 55)],
}


class Command(BaseCommand):
    help = "Load starter menu (safe to run more than once)."

    def handle(self, *args, **opts):
        for i, (cat, items) in enumerate(MENU.items()):
            c, _ = Category.objects.get_or_create(name=cat, defaults={"sort_order": i})
            for name, price in items:
                MenuItem.objects.get_or_create(category=c, name=name, defaults={"price": Decimal(price)})
        self.stdout.write(self.style.SUCCESS("Starter menu loaded. Update the sample prices!"))