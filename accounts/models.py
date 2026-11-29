from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ADMIN = "admin"
    CASHIER = "cashier"
    ROLE_CHOICES = [(ADMIN, "Admin / Owner"), (CASHIER, "Cashier")]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=CASHIER)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.ADMIN
        super().save(*args, **kwargs)