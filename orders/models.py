import uuid
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class CafeSetting(models.Model):
    """One row of café settings. Tax is configurable here, never hardcoded."""
    cafe_name = models.CharField(max_length=100, default="Home Bites Café")
    address = models.CharField(max_length=200, blank=True, default="Vijayapura, Karnataka")
    phone = models.CharField(max_length=30, blank=True)
    gstin = models.CharField("GSTIN (if registered)", max_length=20, blank=True)
    tax_label = models.CharField(max_length=20, default="GST")
    tax_percent = models.DecimalField(
        "Tax %", max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="0 = no tax added.")
    footer_note = models.CharField(max_length=150, blank=True, default="Thank you! Visit again.")
    upi_id = models.CharField("UPI ID", max_length=60, blank=True, help_text="Example: yourname@ybl")
    upi_name = models.CharField("Name shown in UPI app", max_length=60, blank=True,
                                help_text="Your café or account name")
    
    def save(self, *args, **kwargs):
        self.pk = 1  # always exactly one row
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]

    def __str__(self):
        return self.cafe_name


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "New Order"
        ACCEPTED = "accepted", "Accepted"
        PREPARING = "preparing", "Preparing"
        READY = "ready", "Ready"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class Source(models.TextChoices):
        QR = "qr", "QR"
        POS = "pos", "POS"

    ACTIVE = ["new", "accepted", "preparing", "ready"]
    NEXT = {"new": "accepted", "accepted": "preparing", "preparing": "ready", "ready": "completed"}
    NEXT_LABEL = {"new": "Accept", "accepted": "Start Preparing", "preparing": "Mark Ready", "ready": "Complete"}

    order_number = models.CharField(max_length=20, unique=True, editable=False)
    table = models.ForeignKey("tables.CafeTable", null=True, blank=True,
                              on_delete=models.PROTECT, related_name="orders")
    source = models.CharField(max_length=3, choices=Source.choices, default=Source.QR)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.NEW, db_index=True)
    note = models.CharField(max_length=200, blank=True)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order {self.order_number}"

    def save(self, *args, **kwargs):
        creating = self.pk is None
        if creating:
            self.order_number = uuid.uuid4().hex[:12]  # temporary value, replaced just below
        super().save(*args, **kwargs)
        if creating:
            self.order_number = f"{self.pk:03d}"        # 001, 002, 003 ...
            super().save(update_fields=["order_number"])

    def recalculate(self):
        """Add up the items, then add tax using the % from CafeSetting."""
        sub = sum((i.total_price for i in self.items.all()), Decimal("0"))
        pct = CafeSetting.load().tax_percent
        self.subtotal = sub
        self.tax_amount = (sub * pct / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        self.total_amount = self.subtotal + self.tax_amount
        self.save(update_fields=["subtotal", "tax_amount", "total_amount"])

    # payments are loaded together with orders in list pages, so these stay fast
    @property
    def paid_payment(self):
        return next((p for p in self.payments.all() if p.payment_status == Payment.Status.PAID), None)

    @property
    def is_paid(self):
        return self.paid_payment is not None

    @property
    def is_final(self):
        return self.status in (self.Status.COMPLETED, self.Status.CANCELLED)

    @property
    def can_cancel(self):
        return not self.is_final and not self.is_paid

    @property
    def next_status(self):
        return self.NEXT.get(self.status)

    @property
    def next_label(self):
        return self.NEXT_LABEL.get(self.status)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    menu_item = models.ForeignKey("menu.MenuItem", null=True, on_delete=models.SET_NULL)
    # Snapshots: old bills never change when the menu is edited later
    item_name_snapshot = models.CharField(max_length=100)
    price_snapshot = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.item_name_snapshot}"


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = "cash", "Cash"
        UPI = "upi", "UPI"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payments")
    payment_method = models.CharField(max_length=4, choices=Method.choices)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_status = models.CharField(max_length=8, choices=Status.choices, default=Status.PENDING)
    paid_at = models.DateTimeField(null=True, blank=True)
    reference = models.CharField("UPI ref / note", max_length=60, blank=True)
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"{self.order} {self.payment_method} {self.payment_status}"