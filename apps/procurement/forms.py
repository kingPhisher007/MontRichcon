from django import forms

from apps.masters.models import Product, Supplier

from .models import Purchase


class PurchaseForm(forms.ModelForm):
    class Meta:
        model = Purchase
        fields = ("date", "supplier", "product", "quantity", "unit_price", "received_by", "payment_method", "reference", "notes")
        labels = {"product": "Item", "unit_price": "Price each", "received_by": "Received by", "payment_method": "Paid by"}
        widgets = {"date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"), "notes": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # The model's date default is a callable, which makes Django add a hidden "initial" field and
        # report the date as changed on every save. We do not want that.
        self.fields["date"].show_hidden_initial = False
        keep = [self.instance.supplier_id, self.instance.product_id] if self.instance.pk else []
        self.fields["supplier"].queryset = Supplier.objects.filter(is_active=True) | Supplier.objects.filter(pk=keep[0] if keep else None)
        self.fields["product"].queryset = (Product.objects.filter(kind=Product.RAW, is_active=True)
                                           | Product.objects.filter(pk=keep[1] if keep else None, kind=Product.RAW))
        self.fields["supplier"].empty_label = "Choose a supplier"
        self.fields["product"].empty_label = "Choose cement or quarry dust"
        if user is not None and not self.instance.pk:
            self.fields["received_by"].initial = user.display_name
