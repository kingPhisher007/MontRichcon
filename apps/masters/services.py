"""Every change to a master list goes through here so it is permission-checked and audited."""
from decimal import Decimal

from django.db import transaction

from apps.accounts.services import require_perm
from apps.audit import service as audit

from .models import CustomerDestination


def _plain(value):
    if isinstance(value, Decimal):
        return str(value)
    if hasattr(value, "pk"):
        return str(value)
    return value


@transaction.atomic
def create(actor, master, form, request=None):
    require_perm(actor, master.add)
    obj = form.save()
    audit.log(actor, f"{master.key}.created", target=obj,
              detail={k: _plain(v) for k, v in form.cleaned_data.items() if v not in (None, "")}, request=request)
    return obj


@transaction.atomic
def update(actor, master, form, request=None):
    require_perm(actor, master.edit)
    changed = {f: [_plain(form.initial.get(f)), _plain(form.cleaned_data.get(f))] for f in form.changed_data}
    obj = form.save()
    if changed:
        audit.log(actor, f"{master.key}.updated", target=obj, detail=changed, request=request)
    return obj, bool(changed)


@transaction.atomic
def set_active(actor, master, obj, active, request=None):
    require_perm(actor, master.deactivate)
    if obj.is_active == active:
        return False
    obj.is_active = active
    obj.save(update_fields=["is_active"])
    audit.log(actor, f"{master.key}.{'reactivated' if active else 'deactivated'}", target=obj, request=request)
    return True


class DestinationError(ValueError):
    pass


@transaction.atomic
def add_destination(actor, customer, label, request=None):
    require_perm(actor, "customers.edit")
    label = (label or "").strip()
    if not label:
        raise DestinationError("Type the place the blocks are delivered to.")
    if customer.destinations.filter(label__iexact=label).exists():
        raise DestinationError("This customer already has that destination.")
    dest = CustomerDestination.objects.create(customer=customer, label=label[:160])
    audit.log(actor, "customer.destination_added", target=customer, detail={"destination": dest.label}, request=request)
    return dest


@transaction.atomic
def remove_destination(actor, dest, request=None):
    require_perm(actor, "customers.edit")
    customer, label = dest.customer, dest.label
    dest.delete()
    audit.log(actor, "customer.destination_removed", target=customer, detail={"destination": label}, request=request)
