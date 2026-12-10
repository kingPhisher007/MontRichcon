from django import forms

from .models import Block, Customer, Driver, ExpenseCategory, Machine, Product, RawMaterial, Supplier, Vehicle


class MasterForm(forms.ModelForm):
    """Base form. Takes the logged-in user so a form can hide what that user may not change."""

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        field = self._meta.model._meta.get_field("name")
        if field.unique:
            clash = self._meta.model.objects.filter(name__iexact=name)
            if self.instance.pk:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                raise forms.ValidationError("That name is already used. Pick a different one.")
        return name


class ProductForm(MasterForm):
    """A block you sell. Raw materials have their own screen and form."""

    class Meta:
        model = Block
        fields = ("name", "size_inches", "block_type", "selling_price", "low_stock_level")
        labels = {"size_inches": "Size", "block_type": "Type", "selling_price": "Selling price", "low_stock_level": "Low-stock level (blocks)"}

    def __init__(self, *args, can_change_price=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.kind = Product.FINISHED
        self.instance.unit = "block"
        self.can_change_price = can_change_price
        self.fields["size_inches"].required = True
        self.fields["block_type"].required = True
        self.fields["selling_price"].required = False
        if not can_change_price:
            # Without the price permission the field is shown but cannot be changed.
            self.fields["selling_price"].disabled = True
            self.fields["selling_price"].help_text = "You need the permission to change selling prices."

    def clean(self):
        data = super().clean()
        if self.can_change_price is False and self.instance.pk is None:
            raise forms.ValidationError("You can edit products but not set a selling price. Ask the admin to add new blocks.")
        return data


class MaterialForm(MasterForm):
    """Cement (brand, grade, counted in bags, low-stock level) and quarry dust (just a name; only purchases are counted)."""

    class Meta:
        model = RawMaterial
        fields = ("name", "brand", "grade", "unit", "low_stock_level")
        labels = {"brand": "Brand", "grade": "Grade", "low_stock_level": "Low-stock level"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.kind = Product.RAW
        role = self.instance.role
        self.fields["low_stock_level"].help_text = "Warn when stock falls to this number."
        if role == "cement":
            self.fields["unit"].choices = [("bag", "bag")]
            self.fields["unit"].disabled = True
            self.fields["unit"].help_text = "Cement is always counted in bags."
            self.fields["low_stock_level"].label = "Low-stock level (bags)"
            self.fields["brand"].help_text = "For example: Dangote."
            self.fields["grade"].help_text = "For example: 42.5R."
        elif role == "quarry_dust":
            for f in ("brand", "grade", "low_stock_level"):
                del self.fields[f]
            self.fields["unit"].choices = [("trip", "trip")]
            self.fields["unit"].disabled = True
            self.fields["unit"].help_text = "Quarry dust is bought by the trip. Only what you buy is counted, not what is left."
        else:
            self.fields["unit"].choices = [("bag", "bag"), ("trip", "trip")]


class CustomerForm(MasterForm):
    class Meta:
        model = Customer
        fields = ("name", "phone", "address", "notes")
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}


class SupplierForm(MasterForm):
    class Meta:
        model = Supplier
        fields = ("name", "phone", "supplies")


class MachineForm(MasterForm):
    class Meta:
        model = Machine
        fields = ("name",)


class VehicleForm(MasterForm):
    class Meta:
        model = Vehicle
        fields = ("name", "plate", "notes")

    def clean_plate(self):
        plate = self.cleaned_data["plate"].strip().upper()
        clash = Vehicle.objects.filter(plate__iexact=plate)
        if self.instance.pk:
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError("A vehicle with this plate already exists.")
        return plate

    def clean_name(self):
        return self.cleaned_data["name"].strip()


class DriverForm(MasterForm):
    class Meta:
        model = Driver
        fields = ("name", "phone", "notes")

    def clean_name(self):
        return self.cleaned_data["name"].strip()


class ExpenseCategoryForm(MasterForm):
    class Meta:
        model = ExpenseCategory
        fields = ("name",)


FORMS = {
    "Block": ProductForm, "RawMaterial": MaterialForm, "Customer": CustomerForm, "Supplier": SupplierForm, "Machine": MachineForm,
    "Vehicle": VehicleForm, "Driver": DriverForm, "ExpenseCategory": ExpenseCategoryForm,
}
