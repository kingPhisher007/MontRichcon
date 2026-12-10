from django import forms
from django.utils import timezone

from apps.masters.models import Product

from .models import StockMovement


class AdjustForm(forms.Form):
    product = forms.ModelChoiceField(Product.objects.none(), label="Item", empty_label="Choose an item")
    kind = forms.ChoiceField(choices=[(StockMovement.OPENING, "Opening balance: what is on site now"), (StockMovement.ADJUSTMENT, "Correction: add or remove after a count")], label="What is this?")
    quantity = forms.DecimalField(max_digits=12, decimal_places=2, label="Quantity", help_text="Plus adds stock. For a correction, a minus removes it.")
    date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"), initial=timezone.localdate)
    reason = forms.CharField(max_length=200, help_text="For example: counted on site, or 12 bags damaged by rain.")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(is_active=True, track_stock=True)
