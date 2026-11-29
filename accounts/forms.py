from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm, UserCreationForm
from django.core.exceptions import ValidationError

User = get_user_model()


class BootstrapFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            w = field.widget
            if isinstance(w, forms.CheckboxInput):
                cls = "form-check-input"
            elif isinstance(w, forms.Select):
                cls = "form-select"
            else:
                cls = "form-control"
            w.attrs["class"] = (w.attrs.get("class", "") + " " + cls).strip()


class UserCreateForm(BootstrapFormMixin, UserCreationForm):
    class Meta:
        model = User
        fields = ("username", "first_name", "role")
        labels = {"first_name": "Full name", "role": "Role"}


class UserEditForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "role", "is_active")
        labels = {"first_name": "Full name", "is_active": "Active (can log in)"}

    def __init__(self, *args, **kwargs):
        self.editing_self = kwargs.pop("editing_self", False)
        super().__init__(*args, **kwargs)
        if self.editing_self or self.instance.is_superuser:
            self.fields["role"].disabled = True
        if self.editing_self:
            self.fields["is_active"].disabled = True
            self.fields["is_active"].help_text = "You can't deactivate your own account."

    def clean(self):
        data = super().clean()
        u = self.instance
        # never leave the café without an active admin
        if u.pk and u.role == User.ADMIN and u.is_active:
            new_role = data.get("role", u.role)
            new_active = data.get("is_active", u.is_active)
            if new_role != User.ADMIN or not new_active:
                others = User.objects.filter(role=User.ADMIN, is_active=True).exclude(pk=u.pk).exists()
                if not others:
                    raise ValidationError("You need at least one active admin.")
        return data


class StyledSetPasswordForm(BootstrapFormMixin, SetPasswordForm):
    pass


class StyledPasswordChangeForm(BootstrapFormMixin, PasswordChangeForm):
    pass