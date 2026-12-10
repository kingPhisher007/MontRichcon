from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import VoidableRecord
from apps.masters.models import Product, Supplier


class Purchase(VoidableRecord):
    CASH, MOMO, BANK = "cash", "mobile_money", "bank_transfer"
    METHODS = [(CASH, "Cash"), (MOMO, "Mobile money"), (BANK, "Bank transfer")]

    date = models.DateField(default=timezone.localdate, db_index=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchases")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="purchases")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, help_text="Bags of cement, or trips of quarry dust. Part trips are allowed.")
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Price per bag or per trip.")
    total = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    received_by = models.CharField(max_length=120)
    payment_method = models.CharField(max_length=20, choices=METHODS, default=CASH)
    reference = models.CharField(max_length=60, blank=True, help_text="Waybill or invoice number.")
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.date:%d %b %Y} {self.product} x {self.quantity:g}"

    def clean(self):
        if self.product_id and self.product.kind != Product.RAW:
            raise ValidationError({"product": "Only raw materials (cement, quarry dust) are bought here."})
        if self.date and self.date > timezone.localdate():
            raise ValidationError({"date": "The date cannot be in the future."})
        if self.quantity is not None and self.quantity <= 0:
            raise ValidationError({"quantity": "Quantity must be more than zero."})
        if self.unit_price is not None and self.unit_price <= 0:
            raise ValidationError({"unit_price": "Price must be more than zero."})

    def save(self, *args, **kwargs):
        self.total = (Decimal(self.quantity) * Decimal(self.unit_price)).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)
