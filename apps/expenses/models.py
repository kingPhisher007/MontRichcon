from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import VoidableRecord
from apps.masters.models import ExpenseCategory


class Expense(VoidableRecord):
    date = models.DateField(default=timezone.localdate, db_index=True)
    category = models.ForeignKey(ExpenseCategory, on_delete=models.PROTECT, related_name="expenses")
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    paid_by = models.CharField(max_length=120)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.date:%d %b %Y} {self.category}: {self.description}"

    def clean(self):
        if self.date and self.date > timezone.localdate():
            raise ValidationError({"date": "The date cannot be in the future."})
        if self.amount is not None and self.amount <= 0:
            raise ValidationError({"amount": "Amount must be more than zero."})
