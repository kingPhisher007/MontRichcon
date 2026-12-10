from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Staff login. The admin is a user with is_superuser=True and can do everything."""

    phone = models.CharField(max_length=30, blank=True)
    role_template = models.CharField(max_length=40, blank=True, help_text="Template last applied (information only).")

    @property
    def is_admin(self):
        return self.is_active and self.is_superuser

    @property
    def display_name(self):
        return self.get_full_name() or self.get_username()


class UserPermission(models.Model):
    """One permission granted to one user.

    uses_left is NULL for a permanent permission. For a limited-use permission it counts down
    each time the permission is used; at 0 the permission no longer works until the admin grants it again.
    Revoking deletes the row.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="grants")
    code = models.CharField(max_length=64)
    uses_left = models.PositiveIntegerField(null=True, blank=True)
    granted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    granted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "code"], name="one_grant_per_user_code")]
        ordering = ["code"]

    def __str__(self):
        return f"{self.user} {self.code}"

    @property
    def is_usable(self):
        return self.uses_left is None or self.uses_left > 0
