from django import forms
from accounts.forms import BootstrapFormMixin
from orders.models import CafeSetting


class SettingsForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CafeSetting
        fields = ["cafe_name", "address", "phone", "gstin", "tax_label", "tax_percent",
                  "upi_id", "upi_name", "footer_note"]

    def clean_upi_id(self):
        v = self.cleaned_data["upi_id"].strip()
        if v and ("@" not in v or " " in v):
            raise forms.ValidationError("Enter a valid UPI ID like yourname@ybl")
        return v