"""Orders, payments and deliveries. An order is a promise to sell blocks. Payments and deliveries are recorded
against it, separately and at any time, so every mix is possible: pay now and take away, pay part, pay nothing,
deliver at once or in several trips. Nothing is deleted: a mistake is voided with a reason."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import VoidableRecord
from apps.masters.models import Customer, Product

ZERO = Decimal("0")


class Order(VoidableRecord):
    """A void order is a cancelled order."""

    ORDER, SALE = "order", "sale"
    KINDS = [(ORDER, "Order: deliver and pay later"), (SALE, "Sale: sold and delivered today")]
    kind = models.CharField(max_length=10, choices=KINDS, default=ORDER)
    number = models.CharField(max_length=20, blank=True, db_index=True)
    date = models.DateField(default=timezone.localdate, db_index=True)
    customer = models.ForeignKey(Customer, null=True, blank=True, on_delete=models.PROTECT, related_name="orders")
    customer_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=30, blank=True)
    location = models.CharField("Delivery location", max_length=200, blank=True)
    notes = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.number or 'Order'} {self.customer_name}"

    @property
    def is_sale(self):
        return self.kind == self.SALE

    @property
    def kind_label(self):
        return "Sale" if self.is_sale else "Order"

    @property
    def total(self):
        return sum((l.line_total for l in self.lines.all()), ZERO)

    @property
    def paid(self):
        return sum((p.amount for p in self.payments.all() if not p.is_void), ZERO)

    @property
    def balance(self):
        return self.total - self.paid

    @property
    def blocks_ordered(self):
        return sum((l.quantity for l in self.lines.all()), 0)

    @property
    def blocks_delivered(self):
        return sum((l.delivered for l in self.lines.all()), 0)

    @property
    def blocks_left(self):
        return self.blocks_ordered - self.blocks_delivered

    @property
    def pay_status(self):
        if self.is_void:
            return "cancelled"
        if self.total and self.paid >= self.total:
            return "paid"
        return "part" if self.paid > 0 else "unpaid"

    @property
    def delivery_status(self):
        if self.is_void:
            return "cancelled"
        if self.blocks_delivered <= 0:
            return "none"
        return "done" if self.blocks_left <= 0 else "part"

    @property
    def paid_pct(self):
        t = self.total
        return min(100, round(float(self.paid / t) * 100)) if t else 0

    @property
    def delivered_pct(self):
        n = self.blocks_ordered
        return min(100, round(self.blocks_delivered / n * 100)) if n else 0


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_lines", limit_choices_to={"kind": "finished"})
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.quantity} x {self.product}"

    @property
    def line_total(self):
        return (self.quantity or 0) * (self.unit_price or ZERO)

    @property
    def delivered(self):
        return sum((d.quantity for d in self.delivery_lines.all() if not d.delivery.is_void), 0)

    @property
    def remaining(self):
        return self.quantity - self.delivered

    @property
    def delivered_pct(self):
        return min(100, round(self.delivered / self.quantity * 100)) if self.quantity else 0


class Payment(VoidableRecord):
    CASH, MOMO, BANK, OTHER = "cash", "momo", "bank", "other"
    METHODS = [(CASH, "Cash"), (MOMO, "Mobile money"), (BANK, "Bank transfer"), (OTHER, "Other")]

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payments")
    date = models.DateField(default=timezone.localdate, db_index=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=10, choices=METHODS, default=CASH)
    reference = models.CharField(max_length=80, blank=True, help_text="Mobile money or bank reference, if any.")

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.order.number} paid {self.amount}"

    def clean(self):
        if self.date and self.date > timezone.localdate():
            raise ValidationError({"date": "The date cannot be in the future."})
        if self.amount is not None and self.amount <= 0:
            raise ValidationError({"amount": "Amount must be more than zero."})


class Delivery(VoidableRecord):
    """Blocks that left the yard against one order. Recording it takes the blocks out of stock."""

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="deliveries")
    date = models.DateField(default=timezone.localdate, db_index=True)
    notes = models.CharField(max_length=300, blank=True)
    payout = models.DecimalField(max_digits=10, decimal_places=2, default=ZERO,
                                 help_text="Blocks loaded x the payout rate in Settings, fixed when recorded.")

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"Delivery {self.pk} for {self.order.number}"

    @property
    def blocks(self):
        return sum((l.quantity for l in self.lines.all()), 0)


class DeliveryLine(models.Model):
    delivery = models.ForeignKey(Delivery, on_delete=models.CASCADE, related_name="lines")
    order_line = models.ForeignKey(OrderLine, on_delete=models.PROTECT, related_name="delivery_lines")
    quantity = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.quantity} x {self.order_line.product}"
