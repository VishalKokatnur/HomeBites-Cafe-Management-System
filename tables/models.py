import secrets

from django.db import models


def new_token():
    # Random and unguessable, so customers can't edit the link to reach another table
    return secrets.token_urlsafe(16)


class CafeTable(models.Model):
    table_number = models.PositiveIntegerField(unique=True)
    capacity = models.PositiveIntegerField(default=2)
    qr_token = models.CharField(max_length=64, unique=True, default=new_token, editable=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["table_number"]

    def __str__(self):
        return f"Table {self.table_number}"

    @property
    def status(self):
        """Available / Occupied / Billing. Uses orders once Step 6 exists."""
        if not self.is_active:
            return "Inactive"
        orders = getattr(self, "orders", None)   # reverse link from the Order model (Step 6)
        if orders is None:
            return "Available"
        open_orders = orders.exclude(status="cancelled").exclude(payments__payment_status="paid")
        if not open_orders.exists():
            return "Available"
        if not open_orders.exclude(status__in=["ready", "completed"]).exists():
            return "Billing"
        return "Occupied"