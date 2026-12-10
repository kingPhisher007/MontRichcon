from django import forms

from apps.masters.models import Machine, Product

from .models import MachineDay, ProductionRecord


class _Base(forms.ModelForm):
    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # A callable model default would make Django report the date as changed on every save.
        self.fields["date"].show_hidden_initial = False
        pk = self.instance.machine_id if self.instance.pk else None
        self.fields["machine"].queryset = Machine.objects.filter(is_active=True) | Machine.objects.filter(pk=pk)
        self.fields["machine"].empty_label = "Choose a machine"


class ProductionForm(_Base):
    class Meta:
        model = ProductionRecord
        fields = ("date", "machine", "product", "good_blocks", "rejected_blocks", "cement_bags", "dust_trips", "crew", "notes")
        labels = {"good_blocks": "Good blocks", "rejected_blocks": "Rejected blocks", "cement_bags": "Cement used (bags)", "dust_trips": "Quarry dust used (trips)"}
        widgets = {"date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"), "notes": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        pk = self.instance.product_id if self.instance.pk else None
        self.fields["product"].queryset = Product.objects.filter(kind=Product.FINISHED, is_active=True) | Product.objects.filter(pk=pk, kind=Product.FINISHED)
        self.fields["product"].empty_label = "Choose the block made"


class DowntimeForm(_Base):
    class Meta:
        model = MachineDay
        fields = ("date", "machine", "status", "reason", "hours_lost", "notes")
        labels = {"status": "What happened", "hours_lost": "Hours lost"}
        widgets = {"date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}
