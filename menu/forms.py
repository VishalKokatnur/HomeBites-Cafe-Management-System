from django import forms
from accounts.forms import BootstrapFormMixin
from .models import Category, MenuItem


class CategoryForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "description", "sort_order"]


class MenuItemForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = ["category", "name", "description", "price", "image", "is_available", "is_active"]