import io

import qrcode
from django.conf import settings
from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required, staff_required
from .forms import TableForm
from .models import CafeTable


def table_url(request, table):
    """The address a customer's phone opens after scanning the QR."""
    base = settings.SITE_URL or request.build_absolute_uri("/").rstrip("/")
    return base + reverse("customer:menu", args=[table.qr_token])


@staff_required
def table_list(request):
    return render(request, "tables/table_list.html", {
        "tables": CafeTable.objects.all(),
        "site_url": settings.SITE_URL,
    })


def _form(request, instance, title):
    form = TableForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Table saved.")
        return redirect("tables:list")
    return render(request, "partials/form.html", {"form": form, "title": title, "back": "tables:list"})


@admin_required
def table_add(request):
    return _form(request, None, "Add table")


@admin_required
def table_edit(request, pk):
    return _form(request, get_object_or_404(CafeTable, pk=pk), "Edit table")


@admin_required
@require_POST
def table_toggle(request, pk):
    t = get_object_or_404(CafeTable, pk=pk)
    t.is_active = not t.is_active
    t.save(update_fields=["is_active"])
    return redirect("tables:list")


@staff_required
def qr_png(request, pk):
    t = get_object_or_404(CafeTable, pk=pk)
    img = qrcode.make(table_url(request, t), box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return HttpResponse(buf.getvalue(), content_type="image/png")