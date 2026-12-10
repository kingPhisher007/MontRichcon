"""The stock ledger. Stock is never typed in: every change is one row here, and quantities are always added up from
the rows. Rows are never edited or deleted; a mistake is undone by a reversing row."""
from django.conf import settings
from django.db import models

from apps.masters.models import Product


class LedgerError(Exception):
    pass


class LedgerQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise LedgerError("Stock movements cannot be changed.")

    def delete(self):
        raise LedgerError("Stock movements cannot be deleted.")


class StockMovement(models.Model):
    OPENING, PURCHASE, PRODUCTION, USAGE, ADJUSTMENT, REVERSAL, DELIVERY = "opening", "purchase", "production", "usage", "adjustment", "reversal", "delivery"
    KINDS = [(OPENING, "Opening balance"), (PURCHASE, "Purchase"), (PRODUCTION, "Production"), (USAGE, "Used in production"),
             (ADJUSTMENT, "Correction"), (REVERSAL, "Undo"), (DELIVERY, "Delivered to a customer")]

    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="movements")
    date = models.DateField(db_index=True)
    quantity = models.DecimalField(max_digits=12, decimal_places=2, help_text="Plus adds stock, minus removes it.")
    kind = models.CharField(max_length=12, choices=KINDS, db_index=True)
    source_type = models.CharField(max_length=30, blank=True)
    source_id = models.PositiveIntegerField(null=True, blank=True)
    reverses = models.OneToOneField("self", null=True, blank=True, on_delete=models.PROTECT, related_name="reversal")
    available_on = models.DateField(null=True, blank=True, help_text="Newly made blocks are curing until this date.")
    reason = models.CharField(max_length=200, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    objects = LedgerQuerySet.as_manager()

    class Meta:
        ordering = ["-date", "-id"]
        indexes = [models.Index(fields=["source_type", "source_id"])]

    def save(self, *args, **kwargs):
        if self.pk:
            raise LedgerError("Stock movements cannot be changed.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise LedgerError("Stock movements cannot be deleted.")

    def __str__(self):
        return f"{self.date} {self.product} {self.quantity:+g} ({self.kind})"
