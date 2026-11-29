from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import staff_required
from .models import Order
from .services import change_status

FILTERS = {
    "active": "Active",
    "completed": "Completed today",
    "cancelled": "Cancelled today",
    "all": "All today",
}


def _queryset(flt):
    qs = Order.objects.select_related("table").prefetch_related("items", "payments")
    if flt == "active":
        return qs.filter(status__in=Order.ACTIVE).order_by("created_at")  # oldest first
    qs = qs.filter(created_at__date=timezone.localdate())
    if flt in ("completed", "cancelled"):
        qs = qs.filter(status=flt)
    return qs


def _ctx(request):
    flt = request.GET.get("f", "active")
    if flt not in FILTERS:
        flt = "active"
    return {
        "orders": _queryset(flt),
        "filter": flt,
        "filters": FILTERS,
        "new_count": Order.objects.filter(status=Order.Status.NEW).count(),
    }


@staff_required
def board(request):
    return render(request, "orders/board.html", _ctx(request))


@staff_required
def cards(request):
    """Only the order cards. The page fetches this every few seconds."""
    return render(request, "orders/_cards.html", _ctx(request))


@staff_required
@require_POST
def update_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    try:
        change_status(order, request.POST.get("status", ""))
    except ValidationError as e:
        return JsonResponse({"ok": False, "error": e.messages[0]}, status=400)
    return JsonResponse({"ok": True})