from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from menu.models import MenuItem
from .models import Order, OrderItem, Payment

MAX_QTY = 20


def parse_lines(raw):
    """Validate the cart sent by the browser. Only item ids and quantities are trusted.
    Names and prices always come from the database."""
    if not isinstance(raw, list) or not raw or len(raw) > 40:
        raise ValidationError("Your cart is empty.")
    wanted = {}
    for row in raw:
        try:
            item_id, qty = int(row["id"]), int(row["qty"])
        except (KeyError, TypeError, ValueError):
            raise ValidationError("Invalid cart data.")
        if qty < 1:
            raise ValidationError("Invalid quantity.")
        wanted[item_id] = wanted.get(item_id, 0) + qty
    if any(q > MAX_QTY for q in wanted.values()):
        raise ValidationError(f"Maximum {MAX_QTY} of one item per order.")
    found = {i.pk: i for i in MenuItem.objects.filter(pk__in=wanted, is_active=True, is_available=True)}
    if len(found) != len(wanted):
        raise ValidationError("Some items are no longer available. Please refresh the menu.")
    return [(found[pk], qty) for pk, qty in wanted.items()]


@transaction.atomic
def create_order(*, lines, table=None, source=Order.Source.QR, note="", status=Order.Status.NEW):
    order = Order.objects.create(table=table, source=source, status=status, note=note[:200])
    OrderItem.objects.bulk_create([
        OrderItem(order=order, menu_item=item, item_name_snapshot=item.name,
                  price_snapshot=item.price, quantity=qty, total_price=item.price * qty)
        for item, qty in lines
    ])
    order.recalculate()
    return order


@transaction.atomic
def change_status(order, new_status):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if new_status not in Order.Status.values:
        raise ValidationError("Unknown status.")
    if order.is_final:
        raise ValidationError(f"Order is already {order.get_status_display().lower()}.")
    if new_status == Order.Status.CANCELLED and order.payments.filter(payment_status="paid").exists():
        raise ValidationError("A paid order cannot be cancelled.")
    order.status = new_status
    order.save(update_fields=["status"])
    return order


@transaction.atomic
def record_payment(order, method, user=None, reference=""):
    """Staff records a verified payment. This is never called from the customer side."""
    order = Order.objects.select_for_update().get(pk=order.pk)
    if method not in Payment.Method.values:
        raise ValidationError("Choose Cash or UPI.")
    if order.status == Order.Status.CANCELLED:
        raise ValidationError("A cancelled order cannot be paid.")
    if order.payments.filter(payment_status=Payment.Status.PAID).exists():
        raise ValidationError("This order is already paid.")
    payment = Payment.objects.create(
        order=order, payment_method=method, amount=order.total_amount,
        payment_status=Payment.Status.PAID, paid_at=timezone.now(),
        reference=reference[:60], received_by=user)
    # Counter (POS) sales finish when paid. QR orders finish if paid while already Ready.
    if order.source == Order.Source.POS or order.status == Order.Status.READY:
        order.status = Order.Status.COMPLETED
        order.save(update_fields=["status"])
    return payment