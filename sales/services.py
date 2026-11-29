from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce, TruncDate
from django.utils import timezone

from orders.models import Order, OrderItem, Payment

ZERO = Value(Decimal("0"), output_field=DecimalField())


def collected():
    """Only PAID payments on COMPLETED orders count as sales.
    Cancelled and unpaid orders are excluded automatically."""
    return Payment.objects.filter(payment_status=Payment.Status.PAID, order__status=Order.Status.COMPLETED)


def _sum(**kw):
    return Coalesce(Sum("amount", **kw), ZERO, output_field=DecimalField())


def summary(start, end):
    qs = collected().filter(paid_at__date__range=(start, end))
    return qs.aggregate(
        sales=_sum(),
        orders=Count("order", distinct=True),
        cash=_sum(filter=Q(payment_method="cash")),
        upi=_sum(filter=Q(payment_method="upi")),
    )


def daily(start, end):
    rows = (collected().filter(paid_at__date__range=(start, end))
            .annotate(day=TruncDate("paid_at")).values("day")
            .annotate(sales=_sum(), orders=Count("order", distinct=True),
                      cash=_sum(filter=Q(payment_method="cash")),
                      upi=_sum(filter=Q(payment_method="upi")))
            .order_by("day"))
    by_day = {r["day"]: r for r in rows}
    out, d = [], start
    while d <= end:                      # fill empty days with zeros
        r = by_day.get(d, {})
        out.append({"day": d, "sales": r.get("sales", Decimal("0")), "orders": r.get("orders", 0),
                    "cash": r.get("cash", Decimal("0")), "upi": r.get("upi", Decimal("0"))})
        d += timedelta(days=1)
    return out


def top_items(start, end, limit=8):
    ids = collected().filter(paid_at__date__range=(start, end)).values("order_id")
    return (OrderItem.objects.filter(order_id__in=ids).values("item_name_snapshot")
            .annotate(qty=Sum("quantity"), revenue=Sum("total_price")).order_by("-qty")[:limit])


def today():
    return timezone.localdate()