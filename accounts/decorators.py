from functools import wraps

from django.contrib.auth.decorators import login_required
from django.shortcuts import render


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            if not request.user.is_active or request.user.role not in roles:
                return render(request, "403.html", status=403)
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


staff_required = role_required("admin", "cashier")   # owner + cashier
admin_required = role_required("admin")              # owner only