import io
import json

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from urllib.parse import quote

import qrcode
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required, staff_required
from menu.models import Category
from orders.models import CafeSetting, Order, Payment
from orders.services import create_order, parse_lines, record_payment
from tables.models import CafeTable
from .forms import SettingsForm


def _orders():
    return Order.objects.select_related("table").prefetch_related("items", "payments")


@staff_required
def pos(request):
    categories, items_json = [], []
    for c in Category.objects.all():
        items = list(c.items.filter(is_active=True, is_available=True))
        if items:
            categories.append(c)
            items_json += [{"id": i.pk, "name": i.name, "price": float(i.price), "cat": c.pk} for i in items]
    return render(request, "billing/pos.html", {
        "categories": categories,
        "items_json": items_json,
        "tables": CafeTable.objects.filter(is_active=True),
        "tax_percent": float(CafeSetting.load().tax_percent),
    })


@staff_required
@require_POST
def pos_create(request):
    try:
        data = json.loads(request.body or b"{}")
        lines = parse_lines(data.get("items"))
        paid = bool(data.get("paid"))
        method = data.get("method")
        if paid and method not in Payment.Method.values:
            raise ValidationError("Choose Cash or UPI.")   # checked BEFORE saving anything
        table = None
        if data.get("table_id"):
            table = get_object_or_404(CafeTable, pk=int(data["table_id"]), is_active=True)
        order = create_order(lines=lines, table=table, source=Order.Source.POS,
                             status=Order.Status.ACCEPTED, note=str(data.get("note", "")))
        if paid:
            record_payment(order, method, request.user, str(data.get("reference", "")))
    except (ValueError, TypeError):
        return JsonResponse({"ok": False, "error": "Invalid request."}, status=400)
    except ValidationError as e:
        return JsonResponse({"ok": False, "error": e.messages[0]}, status=400)
    url = reverse("billing:bill", args=[order.pk])
    if not paid and method == "upi":
        url += "?method=upi"   # bill screen opens with the UPI QR visible
    return JsonResponse({"ok": True, "url": url})

@staff_required
def open_bills(request):
    orders = (_orders().exclude(status=Order.Status.CANCELLED)
              .exclude(payments__payment_status=Payment.Status.PAID).order_by("created_at"))
    return render(request, "billing/open.html", {"orders": orders})


@staff_required
def history(request):
    q = request.GET.get("q", "").strip()
    orders = _orders().filter(payments__payment_status=Payment.Status.PAID).distinct()
    if q:
        cond = Q(order_number__icontains=q)
        if q.isdigit():
            cond |= Q(table__table_number=int(q))
        orders = orders.filter(cond)
    return render(request, "billing/history.html", {"orders": orders[:100], "q": q})


@staff_required
def bill(request, pk):
    order = get_object_or_404(_orders(), pk=pk)
    return render(request, "billing/bill.html", {"order": order, "payment": order.paid_payment})


@staff_required
@require_POST
def pay(request, pk):
    order = get_object_or_404(Order, pk=pk)
    try:
        record_payment(order, request.POST.get("method"), request.user, request.POST.get("reference", ""))
        messages.success(request, "Payment recorded.")
    except ValidationError as e:
        messages.error(request, e.messages[0])
    return redirect("billing:bill", pk=pk)


@staff_required
def bill_pdf(request, pk):
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    order = get_object_or_404(_orders(), pk=pk)
    cafe, payment = CafeSetting.load(), order.paid_payment
    items = list(order.items.all())
    width, line = 80 * mm, 5.2 * mm
    height = (16 + len(items) + 10) * line
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(width, height))
    y = height - line

    def text(s, bold=False, size=9, right=False, center=False):
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        if right:
            c.drawRightString(width - 4 * mm, y, s)
        elif center:
            c.drawCentredString(width / 2, y, s)
        else:
            c.drawString(4 * mm, y, s)

    text(cafe.cafe_name.replace("é", "e"), bold=True, size=13, center=True); y -= line
    if cafe.address:
        text(cafe.address, size=8, center=True); y -= line
    if cafe.gstin:
        text(f"GSTIN: {cafe.gstin}", size=8, center=True); y -= line
    y -= line / 2
    text(f"Order No: {order.order_number}"); y -= line
    text(f"Table: {order.table.table_number if order.table else 'Takeaway'}"); y -= line
    text(timezone.localtime(order.created_at).strftime("%d %b %Y %I:%M %p")); y -= line
    c.line(4 * mm, y + 2 * mm, width - 4 * mm, y + 2 * mm)
    for i in items:
        text(f"{i.quantity} x {i.item_name_snapshot[:24]}")
        text(f"Rs {i.total_price:.2f}", right=True); y -= line
    c.line(4 * mm, y + 2 * mm, width - 4 * mm, y + 2 * mm)
    if order.tax_amount:
        text("Subtotal"); text(f"Rs {order.subtotal:.2f}", right=True); y -= line
        text(f"{cafe.tax_label} ({cafe.tax_percent}%)"); text(f"Rs {order.tax_amount:.2f}", right=True); y -= line
    text("TOTAL", bold=True, size=11); text(f"Rs {order.total_amount:.2f}", bold=True, size=11, right=True); y -= line * 1.3
    if payment:
        text(f"Payment: {payment.get_payment_method_display()}"); y -= line
        text("Status: Paid", bold=True); y -= line
    else:
        text("Status: UNPAID", bold=True); y -= line
    if cafe.footer_note:
        text(cafe.footer_note.replace("é", "e"), size=8, center=True)
    c.showPage()
    c.save()
    resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="bill-{order.order_number}.pdf"'
    return resp


@admin_required
def settings_page(request):
    form = SettingsForm(request.POST or None, instance=CafeSetting.load())
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Settings saved. New orders will use the new tax rate.")
        return redirect("billing:settings")
    return render(request, "partials/form.html", {"form": form, "title": "Café & tax settings", "back": "sales:dashboard"})

@staff_required
def upi_qr(request, pk):
    """QR with the UPI id and the exact bill amount, for the customer to scan."""
    order = get_object_or_404(Order, pk=pk)
    cafe = CafeSetting.load()
    if not cafe.upi_id or order.status == Order.Status.CANCELLED:
        raise Http404
    link = (f"upi://pay?pa={quote(cafe.upi_id)}&pn={quote(cafe.upi_name or cafe.cafe_name)}"
            f"&am={order.total_amount:.2f}&cu=INR&tn={quote('Order ' + order.order_number)}")
    img = qrcode.make(link, box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return HttpResponse(buf.getvalue(), content_type="image/png")