"""Master data: the lists everything else points at. Nothing here is ever deleted, only deactivated,
so old orders, deliveries and reports keep making sense."""
from django.core.exceptions import ValidationError
from django.db import models


class Product(models.Model):
    FINISHED, RAW = "finished", "raw"
    KINDS = [(FINISHED, "Finished block"), (RAW, "Raw material")]
    HOLLOW, SOLID = "hollow", "solid"
    TYPES = [(HOLLOW, "Hollow"), (SOLID, "Solid")]
    SIZES = [(4, '4"'), (5, '5"'), (6, '6"')]
    UNITS = [("block", "block"), ("bag", "bag"), ("trip", "trip")]

    name = models.CharField(max_length=80, unique=True)
    kind = models.CharField(max_length=10, choices=KINDS, default=FINISHED)
    size_inches = models.PositiveSmallIntegerField(null=True, blank=True, choices=SIZES)
    block_type = models.CharField(max_length=10, blank=True, choices=TYPES)
    unit = models.CharField(max_length=10, choices=UNITS, default="block")
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    low_stock_level = models.PositiveIntegerField(default=0, help_text="Warn when stock falls to this level.")
    is_active = models.BooleanField(default=True)
    # Which raw material production uses up. Set by the system, not editable, so renaming "Cement" is safe.
    ROLES = [("cement", "Cement"), ("quarry_dust", "Quarry dust")]
    role = models.CharField(max_length=20, blank=True, choices=ROLES, editable=False)
    # Cement is identified by brand and grade, not by size and type.
    brand = models.CharField(max_length=60, blank=True)
    grade = models.CharField(max_length=30, blank=True)
    # Quarry dust is only counted as bought (per period); its stock level is not kept. Set by the system.
    track_stock = models.BooleanField(default=True, editable=False)

    class Meta:
        ordering = ["kind", "size_inches", "block_type", "name"]
        constraints = [models.UniqueConstraint(fields=["role"], condition=~models.Q(role=""), name="unique_product_role")]

    def __str__(self):
        extra = " ".join(x for x in (self.brand, self.grade) if x)
        return f"{self.name} ({extra})" if extra and self.kind == self.RAW else self.name

    @property
    def low_stock_text(self):
        if not self.track_stock:
            return "not tracked"
        return f"{self.low_stock_level} {self.unit}s" if self.low_stock_level else "-"

    @property
    def price_text(self):
        return "not set" if self.selling_price is None else f"{self.selling_price:,.2f}"

    @property
    def short_label(self):
        if self.kind != self.FINISHED:
            return self.name
        return f'{self.get_block_type_display()} {self.size_inches}"'

    def clean(self):
        if self.kind == self.FINISHED:
            if not self.size_inches or not self.block_type:
                raise ValidationError("A finished block needs a size and a type (hollow or solid).")
            if self.size_inches == 4 and self.block_type == self.HOLLOW:
                raise ValidationError('There is no hollow 4" block. Choose solid, or a different size.')
            if self.selling_price is None:
                raise ValidationError({"selling_price": "A finished block needs a selling price."})
            clash = Product.objects.filter(kind=self.FINISHED, size_inches=self.size_inches, block_type=self.block_type)
            if self.pk:
                clash = clash.exclude(pk=self.pk)
            if clash.exists():
                raise ValidationError("That size and type already exists. Edit it instead of adding it again.")
        else:
            self.size_inches = None
            self.block_type = ""
            self.selling_price = None


class _KindManager(models.Manager):
    kind = None

    def get_queryset(self):
        return super().get_queryset().filter(kind=self.kind)


class _BlockManager(_KindManager):
    kind = Product.FINISHED


class _RawManager(_KindManager):
    kind = Product.RAW


class Block(Product):
    """The blocks you sell: the Products screen. Same table as Product."""
    objects = _BlockManager()

    class Meta:
        proxy = True
        ordering = ["size_inches", "block_type", "name"]


class RawMaterial(Product):
    """Cement and quarry dust: the Raw materials screen. Same table as Product."""
    objects = _RawManager()

    class Meta:
        proxy = True
        ordering = ["name"]


class Machine(models.Model):
    name = models.CharField(max_length=60, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Customer(models.Model):
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=30, blank=True)
    address = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class CustomerDestination(models.Model):
    """A place this customer has blocks delivered to (a building site, for example)."""

    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="destinations")
    label = models.CharField(max_length=160)

    class Meta:
        ordering = ["label"]

    def __str__(self):
        return self.label


class Supplier(models.Model):
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=30, blank=True)
    supplies = models.CharField(max_length=160, blank=True, help_text="For example: cement, quarry dust.")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Vehicle(models.Model):
    name = models.CharField(max_length=60, help_text="Your own name for it, for example Truck 1.")
    plate = models.CharField(max_length=20, unique=True)
    notes = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.plate})"


class Driver(models.Model):
    """A person who drives. Not necessarily someone who logs in to the system."""

    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=30, blank=True)
    notes = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class ExpenseCategory(models.Model):
    name = models.CharField(max_length=60, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "expense categories"

    def __str__(self):
        return self.name
