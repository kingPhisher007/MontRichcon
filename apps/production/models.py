from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.core.models import VoidableRecord
from apps.masters.models import Machine, Product

REASONS = [("breakdown", "Breakdown"), ("no_power", "No power"), ("no_materials", "No materials"), ("no_workers", "Not enough workers"),
           ("rain", "Rain"), ("maintenance", "Maintenance"), ("other", "Other")]


class ProductionRecord(VoidableRecord):
    date = models.DateField(default=timezone.localdate, db_index=True)
    machine = models.ForeignKey(Machine, on_delete=models.PROTECT, related_name="production")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="production")
    good_blocks = models.PositiveIntegerField(help_text="Good blocks made. These go into stock and cure first.")
    rejected_blocks = models.PositiveIntegerField(default=0, help_text="Broken or poor blocks. They never enter stock.")
    cement_bags = models.DecimalField(max_digits=8, decimal_places=2, default=0, help_text="Bags of cement used.")
    dust_trips = models.DecimalField(max_digits=8, decimal_places=2, default=0, help_text="Trips of quarry dust used. Part trips are allowed.")
    crew = models.CharField(max_length=200, blank=True, help_text="Who worked on the machine.")
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "machine__name", "-id"]
        constraints = [models.UniqueConstraint(fields=["date", "machine", "product"], condition=Q(is_void=False), name="one_live_record_per_machine_day_product")]

    def __str__(self):
        return f"{self.date:%d %b %Y} {self.machine}: {self.good_blocks} {self.product}"

    @property
    def yield_per_bag(self):
        return round(self.good_blocks / float(self.cement_bags), 1) if self.cement_bags else None

    def clean(self):
        errors = {}
        if self.date and self.date > timezone.localdate():
            errors["date"] = "The date cannot be in the future."
        if self.product_id and self.product.kind != Product.FINISHED:
            errors["product"] = "Choose a finished block."
        if (self.good_blocks or 0) + (self.rejected_blocks or 0) == 0:
            errors["good_blocks"] = "Enter the blocks made. If the machine did not work, record downtime instead."
        if self.cement_bags is not None and self.cement_bags < 0:
            errors["cement_bags"] = "Cannot be negative."
        if self.dust_trips is not None and self.dust_trips < 0:
            errors["dust_trips"] = "Cannot be negative."
        if self.date and self.machine_id and MachineDay.objects.filter(
                date=self.date, machine_id=self.machine_id, status=MachineDay.DOWN, is_void=False).exists():
            errors["machine"] = "This machine is marked as not working that day. Void the downtime entry first."
        if self.date and self.machine_id and self.product_id and "machine" not in errors:
            clash = ProductionRecord.objects.filter(date=self.date, machine_id=self.machine_id, product_id=self.product_id, is_void=False)
            if self.pk:
                clash = clash.exclude(pk=self.pk)
            if clash.exists():
                errors["product"] = "This machine already has a record for this block on this day. Edit that record instead."
        if errors:
            raise ValidationError(errors)


class MachineDay(VoidableRecord):
    """A day a machine did not work, or worked but lost time. A day with neither is simply 'not entered'."""

    DOWN, PARTIAL = "down", "partial"
    STATUSES = [(DOWN, "Did not work"), (PARTIAL, "Worked, but lost time")]

    date = models.DateField(default=timezone.localdate, db_index=True)
    machine = models.ForeignKey(Machine, on_delete=models.PROTECT, related_name="days")
    status = models.CharField(max_length=10, choices=STATUSES, default=DOWN)
    reason = models.CharField(max_length=20, choices=REASONS)
    hours_lost = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True, help_text="Needed when the machine worked but lost time.")
    notes = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-date", "machine__name", "-id"]
        constraints = [models.UniqueConstraint(fields=["date", "machine"], condition=Q(is_void=False), name="one_live_downtime_per_machine_day")]

    def __str__(self):
        return f"{self.date:%d %b %Y} {self.machine}: {self.get_status_display()} ({self.get_reason_display()})"

    def clean(self):
        errors = {}
        if self.date and self.date > timezone.localdate():
            errors["date"] = "The date cannot be in the future."
        if self.status == self.PARTIAL and not self.hours_lost:
            errors["hours_lost"] = "Say how many hours were lost."
        if self.hours_lost is not None and not (0 < self.hours_lost <= 24):
            errors["hours_lost"] = "Hours lost must be between 0 and 24."
        if self.status == self.DOWN and self.date and self.machine_id and ProductionRecord.objects.filter(
                date=self.date, machine_id=self.machine_id, is_void=False).exists():
            errors["status"] = "Production is already recorded for this machine on this day. Void it first, or choose 'Worked, but lost time'."
        if self.date and self.machine_id and "status" not in errors:
            clash = MachineDay.objects.filter(date=self.date, machine_id=self.machine_id, is_void=False)
            if self.pk:
                clash = clash.exclude(pk=self.pk)
            if clash.exists():
                errors["machine"] = "This machine already has a downtime entry for this day. Edit that entry instead."
        if errors:
            raise ValidationError(errors)
