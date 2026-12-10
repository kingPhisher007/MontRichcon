from decimal import Decimal

from django import forms
from django.forms import inlineformset_factory
from django.utils import timezone

from apps.masters.models import Customer, Product

from .models import Delivery, Order, OrderLine, Payment

DATE = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


class OrderForm(forms.ModelForm):
    """The order header. When creating, the payment taken at the counter can be entered in the same step."""

    kind = forms.ChoiceField(label="Save as", choices=Order.KINDS, initial=Order.ORDER, required=False,
                             help_text="An order is saved so you can deliver and take payment later. A sale is sold and delivered now, so stock goes down straight away.")
    pay_amount = forms.DecimalField(label="Paid now", required=False, min_value=Decimal("0"), max_digits=12, decimal_places=2,
                                    help_text="Leave empty if the customer has not paid yet.")
    pay_method = forms.ChoiceField(label="Paid by", choices=Payment.METHODS, required=False, initial=Payment.CASH)
    pay_reference = forms.CharField(label="Reference", max_length=80, required=False)

    class Meta:
        model = Order
        fields = ("date", "customer", "customer_name", "phone", "location", "notes")
        labels = {"customer": "Existing customer (optional)", "customer_name": "Customer name", "location": "Delivery location"}
        widgets = {"date": DATE}

    def __init__(self, *args, with_payment=False, can_sell=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not can_sell:  # a sale delivers blocks, so it needs the deliveries permission
            del self.fields["kind"]
        self.fields["date"].show_hidden_initial = False
        cust_pk = self.instance.customer_id if self.instance.pk else None
        self.fields["customer"].queryset = Customer.objects.filter(is_active=True) | Customer.objects.filter(pk=cust_pk)
        self.fields["customer"].empty_label = "New or walk-in customer"
        self.fields["customer_name"].required = False
        if not with_payment:
            for f in ("pay_amount", "pay_method", "pay_reference"):
                del self.fields[f]

    def clean(self):
        data = super().clean()
        cust = data.get("customer")
        if cust:
            data["customer_name"] = data.get("customer_name") or cust.name
            data["phone"] = data.get("phone") or cust.phone
            data["location"] = data.get("location") or cust.address
        if not data.get("customer_name"):
            self.add_error("customer_name", "Enter the customer's name, or choose an existing customer.")
        if data.get("date") and data["date"] > timezone.localdate():
            self.add_error("date", "The date cannot be in the future.")
        return data


class LineForm(forms.ModelForm):
    class Meta:
        model = OrderLine
        fields = ("product", "quantity", "unit_price")
        labels = {"unit_price": "Price each"}

    def __init__(self, *args, can_change_price=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.can_change_price = can_change_price
        pk = self.instance.product_id if self.instance.pk else None
        self.fields["product"].queryset = (Product.objects.filter(kind="finished", is_active=True) | Product.objects.filter(pk=pk))
        self.fields["product"].empty_label = "Choose a block"
        self.fields["quantity"].min_value = 1
        self.fields["quantity"].widget.attrs.update({"min": 1, "inputmode": "numeric"})
        self.fields["unit_price"].required = False
        self.fields["unit_price"].help_text = "" if can_change_price else "Set by the product price."
        if not can_change_price:
            self.fields["unit_price"].widget.attrs["readonly"] = True

    def clean(self):
        data = super().clean()
        product = data.get("product")
        if not product:
            return data
        if not data.get("quantity"):
            self.add_error("quantity", "Enter how many blocks.")
        if product.selling_price is None:
            self.add_error("product", f"{product.name} has no selling price yet. Set it under Products first.")
            return data
        # Without the permission, the product price always wins, whatever was submitted.
        if not self.can_change_price or data.get("unit_price") in (None, ""):
            data["unit_price"] = product.selling_price
        elif data["unit_price"] <= 0:
            self.add_error("unit_price", "Price must be more than zero.")
        self.instance.unit_price = data.get("unit_price")
        return data


class BaseLineFormSet(forms.BaseInlineFormSet):
    def clean(self):
        super().clean()
        seen = set()
        live = 0
        for f in self.forms:
            if not getattr(f, "cleaned_data", None) or f.cleaned_data.get("DELETE") or not f.cleaned_data.get("product"):
                continue
            live += 1
            pid = f.cleaned_data["product"].pk
            if pid in seen:
                raise forms.ValidationError("Each block can be on the order once. Add the quantities together.")
            seen.add(pid)
        if not live:
            raise forms.ValidationError("Add at least one block to the order.")


LineFormSet = inlineformset_factory(Order, OrderLine, form=LineForm, formset=BaseLineFormSet, extra=2, can_delete=True)


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ("date", "amount", "method", "reference")
        widgets = {"date": DATE}

    def __init__(self, *args, order=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.order = order
        self.fields["date"].show_hidden_initial = False
        if order is not None and not self.is_bound:
            self.fields["amount"].initial = max(order.balance, 0) or None

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if self.order is not None and amount > self.order.balance:
            raise forms.ValidationError(f"That is more than the balance of {self.order.balance:,.2f}.")
        return amount


class DeliveryForm(forms.Form):
    """One quantity box per order line that still has blocks to deliver."""

    date = forms.DateField(widget=DATE, initial=timezone.localdate)
    notes = forms.CharField(max_length=300, required=False, label="Notes", help_text="Truck, who loaded, anything worth remembering.")

    def __init__(self, *args, order, **kwargs):
        super().__init__(*args, **kwargs)
        self.order = order
        self.line_fields = []
        for line in order.lines.select_related("product"):
            left = line.remaining
            if left <= 0:
                continue
            name = f"line_{line.pk}"
            self.fields[name] = forms.IntegerField(label=f"{line.product.name} (ordered {line.quantity}, {left} left)", required=False,
                                                   min_value=0, max_value=left, initial=left, widget=forms.NumberInput(attrs={"min": 0, "max": left}))
            self.line_fields.append((line, name))

    def clean_date(self):
        d = self.cleaned_data["date"]
        if d > timezone.localdate():
            raise forms.ValidationError("The date cannot be in the future.")
        if d < self.order.date:
            raise forms.ValidationError("The delivery cannot be before the order date.")
        return d

    def clean(self):
        data = super().clean()
        if not any((data.get(n) or 0) > 0 for _, n in self.line_fields):
            raise forms.ValidationError("Enter how many blocks went out on at least one line.")
        return data

    def quantities(self):
        return [(line, self.cleaned_data.get(name) or 0) for line, name in self.line_fields if (self.cleaned_data.get(name) or 0) > 0]
