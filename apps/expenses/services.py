"""Create, change and void expenses. Every change is permission-checked and audited."""
from decimal import Decimal

from django.db import transaction

from apps.accounts.services import require_perm
from apps.audit import service as audit
from apps.core import records


def _plain(v):
    return str(v) if isinstance(v, Decimal) or hasattr(v, "pk") or hasattr(v, "isoformat") else v


@transaction.atomic
def create(actor, form, request=None):
    require_perm(actor, "expenses.add")
    obj = form.save(commit=False)
    obj.created_by = actor
    obj.save()
    audit.log(actor, "expense.created", target=obj, detail={"total": str(getattr(obj, "total", getattr(obj, "amount", "")))}, request=request)
    return obj


@transaction.atomic
def update(actor, form, request=None):
    require_perm(actor, "expenses.edit")
    if form.instance.is_void:
        raise records.VoidError("A void record cannot be changed.")
    changed = {f: [_plain(form.initial.get(f)), _plain(form.cleaned_data.get(f))] for f in form.changed_data}
    obj = form.save()
    if changed:
        audit.log(actor, "expense.updated", target=obj, detail=changed, request=request)
    return obj, bool(changed)


@transaction.atomic
def void(actor, obj, reason, request=None):
    records.void(actor, obj, reason, "expenses.delete", "expense.voided", request=request)
