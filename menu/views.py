from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required
from .forms import CategoryForm, MenuItemForm
from .models import Category, MenuItem


@admin_required
def item_list(request):
    show_inactive = request.GET.get("inactive") == "1"
    items = MenuItem.objects.select_related("category")
    if not show_inactive:
        items = items.filter(is_active=True)
    return render(request, "menu/item_list.html", {"items": items, "show_inactive": show_inactive})


def _form(request, form_class, instance, title, back):
    form = form_class(request.POST or None, request.FILES or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Saved.")
        return redirect(back)
    return render(request, "partials/form.html", {"form": form, "title": title, "back": back})


@admin_required
def item_add(request):
    return _form(request, MenuItemForm, None, "Add menu item", "menu:list")


@admin_required
def item_edit(request, pk):
    return _form(request, MenuItemForm, get_object_or_404(MenuItem, pk=pk), "Edit menu item", "menu:list")


@admin_required
@require_POST
def item_toggle(request, pk):
    item = get_object_or_404(MenuItem, pk=pk)
    item.is_available = not item.is_available
    item.save(update_fields=["is_available"])
    return redirect("menu:list")


@admin_required
@require_POST
def item_delete(request, pk):
    """'Delete' only hides the item, so old bills and reports stay correct."""
    item = get_object_or_404(MenuItem, pk=pk)
    item.is_active = not item.is_active
    item.save(update_fields=["is_active"])
    messages.success(request, f"{item.name} {'restored' if item.is_active else 'removed from menu'}.")
    return redirect("menu:list")


@admin_required
def category_list(request):
    return render(request, "menu/category_list.html", {"categories": Category.objects.all()})


@admin_required
def category_add(request):
    return _form(request, CategoryForm, None, "Add category", "menu:categories")


@admin_required
def category_edit(request, pk):
    return _form(request, CategoryForm, get_object_or_404(Category, pk=pk), "Edit category", "menu:categories")