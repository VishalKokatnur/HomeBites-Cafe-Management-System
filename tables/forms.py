from django import forms
from accounts.forms import BootstrapFormMixin
from .models import CafeTable


class TableForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CafeTable
        fields = ["table_number", "capacity", "is_active"]