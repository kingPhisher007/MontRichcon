from django import forms

from apps.masters.models import ExpenseCategory

from .models import Expense


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ("date", "category", "description", "amount", "paid_by")
        labels = {"paid_by": "Paid by"}
        widgets = {"date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # The model's date default is a callable, which makes Django add a hidden "initial" field and
        # report the date as changed on every save. We do not want that.
        self.fields["date"].show_hidden_initial = False
        pk = self.instance.category_id if self.instance.pk else None
        self.fields["category"].queryset = ExpenseCategory.objects.filter(is_active=True) | ExpenseCategory.objects.filter(pk=pk)
        self.fields["category"].empty_label = "Choose a category"
        if user is not None and not self.instance.pk:
            self.fields["paid_by"].initial = user.display_name
