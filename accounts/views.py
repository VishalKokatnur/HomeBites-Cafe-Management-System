from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.views import PasswordChangeView
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST

from .decorators import admin_required
from .forms import (StyledPasswordChangeForm, StyledSetPasswordForm,
                    UserCreateForm, UserEditForm)

User = get_user_model()


@admin_required
def user_list(request):
    users = User.objects.order_by("-is_active", "role", "username")
    return render(request, "accounts/user_list.html", {"users": users})


@admin_required
def user_add(request):
    form = UserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        u = form.save()
        messages.success(request, f"{u.username} added as {u.get_role_display()}.")
        return redirect("accounts:users")
    return render(request, "partials/form.html",
                  {"form": form, "title": "Add staff user", "back": "accounts:users"})


@admin_required
def user_edit(request, pk):
    u = get_object_or_404(User, pk=pk)
    form = UserEditForm(request.POST or None, instance=u, editing_self=(u.pk == request.user.pk))
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "User updated.")
        return redirect("accounts:users")
    return render(request, "partials/form.html",
                  {"form": form, "title": f"Edit {u.username}", "back": "accounts:users"})


@admin_required
@require_POST
def user_toggle(request, pk):
    u = get_object_or_404(User, pk=pk)
    if u.pk == request.user.pk:
        messages.error(request, "You can't deactivate your own account.")
    elif (u.is_active and u.role == User.ADMIN and
          not User.objects.filter(role=User.ADMIN, is_active=True).exclude(pk=u.pk).exists()):
        messages.error(request, "You need at least one active admin.")
    else:
        u.is_active = not u.is_active
        u.save(update_fields=["is_active"])
        messages.success(request, f"{u.username} {'activated' if u.is_active else 'deactivated'}.")
    return redirect("accounts:users")


@admin_required
def user_password(request, pk):
    u = get_object_or_404(User, pk=pk)
    form = StyledSetPasswordForm(u, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        if u.pk == request.user.pk:
            update_session_auth_hash(request, u)   # keep the owner logged in
        messages.success(request, f"New password set for {u.username}.")
        return redirect("accounts:users")
    return render(request, "partials/form.html",
                  {"form": form, "title": f"Set new password for {u.username}", "back": "accounts:users"})


class MyPasswordChange(PasswordChangeView):
    form_class = StyledPasswordChangeForm
    template_name = "partials/form.html"
    success_url = reverse_lazy("sales:dashboard")
    extra_context = {"title": "Change my password", "back": "sales:dashboard"}

    def form_valid(self, form):
        messages.success(self.request, "Password changed.")
        return super().form_valid(form)