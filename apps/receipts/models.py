from django.conf import settings
from django.db import models


class Receipt(models.Model):
    """One receipt per payment, numbered without gaps. It is never deleted: if its payment is voided the receipt
    stays in the list marked VOID, so the number is still accounted for."""

    payment = models.OneToOneField("orders.Payment", on_delete=models.PROTECT, related_name="receipt")
    number = models.CharField(max_length=30, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return self.number

    @property
    def is_void(self):
        return self.payment.is_void

    @property
    def doc_kind(self):
        return PrintLog.RECEIPT

    @property
    def prints(self):
        return PrintLog.objects.filter(kind=PrintLog.RECEIPT, object_id=self.pk).count()


class PrintLog(models.Model):
    """Every time a receipt or delivery note is printed. The first print is the original; later ones are DUPLICATE."""

    RECEIPT, NOTE = "receipt", "delivery_note"
    KINDS = [(RECEIPT, "Receipt"), (NOTE, "Delivery note")]

    kind = models.CharField(max_length=14, choices=KINDS)
    object_id = models.PositiveIntegerField()
    copy_no = models.PositiveIntegerField(help_text="1 is the original, 2 and up are duplicates.")
    printed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    printed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["kind", "object_id"])]
        constraints = [models.UniqueConstraint(fields=["kind", "object_id", "copy_no"], name="one_print_per_copy")]
