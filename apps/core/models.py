from django.conf import settings
from django.db import models


class SiteSetting(models.Model):
    """A business setting stored as text and converted by apps/core/registry.py."""

    key = models.CharField(max_length=60, unique=True)
    value = models.CharField(max_length=200)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.key}={self.value}"


class FeatureFlag(models.Model):
    """On/off switch for a plugin. A plugin with no row (or enabled=False) is off."""

    key = models.CharField(max_length=60, unique=True)
    enabled = models.BooleanField(default=False)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    changed_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.key}: {'on' if self.enabled else 'off'}"


class VoidableRecord(models.Model):
    """Base for money records (purchases, expenses). They are never deleted: a record is voided with a reason,
    stays visible, and no longer counts in totals."""

    created_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    is_void = models.BooleanField(default=False)
    void_reason = models.CharField(max_length=200, blank=True)
    voided_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    voided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True
