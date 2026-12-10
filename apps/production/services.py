"""Record, change and void production and downtime. Production also moves stock (see apps/stock)."""
from decimal import Decimal

from django.db import transaction

from apps.accounts.services import require_perm
from apps.audit import service as audit
from apps.core import records
from apps.stock import services as stock

_STOCK_FIELDS = {"date", "product", "good_blocks", "cement_bags", "dust_trips"}


def _plain(v):
    return str(v) if isinstance(v, Decimal) or hasattr(v, "pk") or hasattr(v, "isoformat") else v


@transaction.atomic
def create_production(actor, form, request=None):
    require_perm(actor, "production.add")
    obj = form.save(commit=False)
    obj.created_by = actor
    obj.save()
    stock.post_production(actor, obj)
    audit.log(actor, "production.created", target=obj, detail={
        "good": obj.good_blocks, "rejected": obj.rejected_blocks, "cement_bags": str(obj.cement_bags), "dust_trips": str(obj.dust_trips)}, request=request)
    return obj


@transaction.atomic
def update_production(actor, form, request=None):
    require_perm(actor, "production.edit")
    if form.instance.is_void:
        raise records.VoidError("A void record cannot be changed.")
    changed = {f: [_plain(form.initial.get(f)), _plain(form.cleaned_data.get(f))] for f in form.changed_data}
    obj = form.save()
    if changed:
        if _STOCK_FIELDS & set(changed):
            stock.reverse_source(actor, obj, "Production record changed")
            stock.post_production(actor, obj)
        audit.log(actor, "production.updated", target=obj, detail=changed, request=request)
    return obj, bool(changed)


@transaction.atomic
def void_production(actor, obj, reason, request=None):
    records.void(actor, obj, reason, "production.delete", "production.voided", request=request)
    stock.reverse_source(actor, obj, "Production voided")


@transaction.atomic
def create_downtime(actor, form, request=None):
    require_perm(actor, "production.add")
    obj = form.save(commit=False)
    obj.created_by = actor
    obj.save()
    audit.log(actor, "downtime.created", target=obj, detail={"status": obj.status, "reason": obj.reason, "hours_lost": _plain(obj.hours_lost)}, request=request)
    return obj


@transaction.atomic
def update_downtime(actor, form, request=None):
    require_perm(actor, "production.edit")
    if form.instance.is_void:
        raise records.VoidError("A void record cannot be changed.")
    changed = {f: [_plain(form.initial.get(f)), _plain(form.cleaned_data.get(f))] for f in form.changed_data}
    obj = form.save()
    if changed:
        audit.log(actor, "downtime.updated", target=obj, detail=changed, request=request)
    return obj, bool(changed)


@transaction.atomic
def void_downtime(actor, obj, reason, request=None):
    records.void(actor, obj, reason, "production.delete", "downtime.voided", request=request)
