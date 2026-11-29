from datetime import date, timedelta

from django.shortcuts import render

from accounts.decorators import admin_required, staff_required
from orders.models import Order
from . import services as s


@staff_required
def dashboard(request):
    t = s.today()
    todays = Order.objects.filter(created_at__date=t).exclude(status=Order.Status.CANCELLED)
    ctx = {
        "stats": s.summary(t, t),
        "orders_today": todays.count(),
        "pending": Order.objects.filter(status__in=Order.ACTIVE).count(),
        "completed": todays.filter(status=Order.Status.COMPLETED).count(),
    }
    return render(request, "dashboard/dashboard.html", ctx)


def _parse(value, default):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return default


@admin_required
def report(request):
    t = s.today()
    start = _parse(request.GET.get("from"), t - timedelta(days=13))
    end = _parse(request.GET.get("to"), t)
    if start > end:
        start, end = end, start
    if (end - start).days > 366:
        start = end - timedelta(days=366)
    ctx = {
        "start": start,
        "end": end,
        "rows": list(reversed(s.daily(start, end))),      # newest day first in the table
        "range_stats": s.summary(start, end),
        "today": s.summary(t, t),
        "yesterday": s.summary(t - timedelta(days=1), t - timedelta(days=1)),
        "week": s.summary(t - timedelta(days=6), t),
        "month": s.summary(t.replace(day=1), t),
    }
    return render(request, "sales/report.html", ctx)