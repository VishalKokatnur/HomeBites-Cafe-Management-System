import io
import json
import time
import urllib.request
from urllib.parse import urlparse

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

_tunnel_cache = {"at": 0.0, "url": ""}


def _is_local(url):
    return (urlparse(url).hostname or "") in ("127.0.0.1", "localhost", "0.0.0.0", "::1")


def _quick_tunnel_url():
    """Laptop only: ask the running cloudflared tunnel for its own address.
    Returns '' when no tunnel is running (or on the live site)."""
    if not settings.DEBUG:
        return ""
    if time.time() - _tunnel_cache["at"] < 5:          # don't ask again within 5 seconds
        return _tunnel_cache["url"]
    url = ""
    for port in range(20241, 20246):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/quicktunnel", timeout=0.4) as r:
                host = json.loads(r.read().decode()).get("hostname", "")
            if host.endswith(".trycloudflare.com"):
                url = "https://" + host
                break
        except Exception:
            continue
    _tunnel_cache.update(at=time.time(), url=url)
    return url


def qr_base(request):
    """The address put inside QR codes.
    1) SITE_URL if you set it  2) the tunnel address if the page was opened through the tunnel
    3) on 127.0.0.1: the running tunnel's address, if there is one  4) otherwise the page's own address."""
    if settings.SITE_URL:
        return settings.SITE_URL
    base = request.build_absolute_uri("/").rstrip("/")
    host = urlparse(base).hostname or ""
    if host.endswith(".trycloudflare.com"):
        return "https://" + base.split("://", 1)[1]    # the tunnel is always https
    if _is_local(base):
        return _quick_tunnel_url() or base
    return base


def table_url(request, table, base=None):
    """The address a customer's phone opens after scanning the QR."""
    return (base or qr_base(request)) + reverse("customer:menu", args=[table.qr_token])


@staff_required
def table_list(request):
    base = qr_base(request)
    tables = list(CafeTable.objects.all())
    for t in tables:
        t.qr_link = table_url(request, t, base)        # the exact address inside this table's QR
    return render(request, "tables/table_list.html", {
        "tables": tables,
        "qr_base": base,
        "qr_local": _is_local(base),                   # True = QR codes only work on this computer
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