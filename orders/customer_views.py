import io
import json
from datetime import timedelta
from urllib.parse import quote

import qrcode
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from menu.models import Category
from tables.models import CafeTable
from .models import CafeSetting, Order
from .services import create_order, parse_lines

MAX_QR_ORDERS_PER_5_MIN = 6  # basic protection against spam from one table


def _table_or_404(token):
    # The table is found ONLY from the random token. Customers never send a table number.
    table = CafeTable.objects.filter(qr_token=token).first()
    if table is None:
        raise Http404
    return table


def menu_page(request, token):
    table = _table_or_404(token)
    if not table.is_active:
        return render(request, "customer/unavailable.html", status=404)
    groups = []
    for c in Category.objects.all():
        items = c.items.filter(is_active=True, is_available=True)
        if items:
            groups.append({"category": c, "items": items})
    return render(request, "customer/menu.html", {"table": table, "groups": groups})


@require_POST
def place_order(request, token):
    table = _table_or_404(token)
    if not table.is_active:
        return JsonResponse({"ok": False, "error": "This table is not taking orders."}, status=404)
    try:
        payload = json.loads(request.body or b"{}")
        lines = parse_lines(payload.get("items"))
    except (ValueError, AttributeError):
        return JsonResponse({"ok": False, "error": "Invalid request."}, status=400)
    except ValidationError as e:
        return JsonResponse({"ok": False, "error": e.messages[0]}, status=400)

    recent = Order.objects.filter(table=table, source=Order.Source.QR,
                                  created_at__gte=timezone.now() - timedelta(minutes=5)).count()
    if recent >= MAX_QR_ORDERS_PER_5_MIN:
        return JsonResponse({"ok": False, "error": "Too many orders. Please call the staff."}, status=429)

    note = str(payload.get("note", ""))[:200]
    order = create_order(lines=lines, table=table, source=Order.Source.QR, note=note)
    return JsonResponse({"ok": True, "url": reverse("customer:confirm", args=[token, order.pk])})


def _order_for(token, pk):
    table = _table_or_404(token)
    # The order must belong to THIS table's token
    return get_object_or_404(Order.objects.prefetch_related("items", "payments"), pk=pk, table=table)


def _upi_qs(order, cafe):
    """Payment details shared by every UPI link: UPI id, name, exact amount, order number.
    The amount always comes from the database, never from the phone."""
    if not cafe.upi_id:
        return ""
    return (f"pa={quote(cafe.upi_id)}&pn={quote(cafe.upi_name or cafe.cafe_name)}"
            f"&am={order.total_amount:.2f}&cu=INR&tn={quote('Order ' + order.order_number)}")


def _upi_link(order, cafe):
    qs = _upi_qs(order, cafe)
    return f"upi://pay?{qs}" if qs else ""


def _payable(order):
    return not order.is_paid and order.status != Order.Status.CANCELLED


def confirm(request, token, pk):
    order = _order_for(token, pk)
    qs = _upi_qs(order, CafeSetting.load()) if _payable(order) else ""
    return render(request, "customer/confirm.html",
                  {"order": order, "table": order.table, "token": token, "upi_qs": qs})


def pay_qr(request, token, pk):
    order = _order_for(token, pk)
    cafe = CafeSetting.load()
    if not _payable(order) or not cafe.upi_id:
        raise Http404
    img = qrcode.make(_upi_link(order, cafe), box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return HttpResponse(buf.getvalue(), content_type="image/png")


def order_status(request, token, pk):
    order = _order_for(token, pk)
    return JsonResponse({"status": order.status, "label": order.get_status_display(), "paid": order.is_paid})