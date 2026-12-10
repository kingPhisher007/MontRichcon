"""Create and change orders, payments and deliveries. Every change is permission-checked and audited.
Stock moves only when a delivery is recorded (or voided), never when an order is placed."""
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.accounts.services import has_perm_code, require_perm
from apps.audit import service as audit
from apps.core import records
from apps.core.services import get_setting
from apps.receipts import services as receipts
from apps.stock import services as stock
from apps.stock.models import StockMovement

from .models import Delivery, DeliveryLine, Order, Payment


class OrderError(ValueError):
    pass


def _add_payment(actor, order, amount, method, reference, date, request):
    p = Payment.objects.create(order=order, date=date, amount=amount, method=method, reference=reference or "", created_by=actor)
    r = receipts.issue_for(p)
    audit.log(actor, "payment.created", target=p, detail={"order": order.number, "amount": str(amount), "method": method, "receipt": r.number}, request=request)
    return p


@transaction.atomic
def create_order(actor, form, formset, request=None):
    require_perm(actor, "orders.add")
    pay = form.cleaned_data.get("pay_amount") or Decimal("0")
    if pay > 0:
        require_perm(actor, "payments.add")
    sale = form.cleaned_data.get("kind") == Order.SALE
    if sale:
        require_perm(actor, "deliveries.add")
    order = form.save(commit=False)
    order.kind = Order.SALE if sale else Order.ORDER
    order.customer_name = form.cleaned_data["customer_name"]
    order.phone, order.location = form.cleaned_data.get("phone", ""), form.cleaned_data.get("location", "")
    order.created_by = actor
    order.save()
    order.number = f"{'SAL' if sale else 'ORD'}-{order.pk:04d}"
    order.save(update_fields=["number"])
    formset.instance = order
    formset.save()
    if pay > Decimal("0"):
        if pay > order.total:
            raise OrderError(f"The payment of {pay:,.2f} is more than the order total of {order.total:,.2f}.")
        _add_payment(actor, order, pay, form.cleaned_data.get("pay_method") or Payment.CASH,
                     form.cleaned_data.get("pay_reference"), order.date, request)
    audit.log(actor, "order.created", target=order, detail={"kind": order.kind, "total": str(order.total), "blocks": order.blocks_ordered}, request=request)
    warnings = []
    if sale:
        order = Order.objects.get(pk=order.pk)  # re-read: the line and payment totals above were cached before they existed
        qty = [(line, line.quantity) for line in order.lines.select_related("product")]
        _, warnings = _deliver(actor, order, order.date, "Sale", qty, request)
    order.sale_warnings = warnings
    return order


def can_edit_lines(order):
    return not order.deliveries.filter(is_void=False).exists()


@transaction.atomic
def update_order(actor, form, formset, request=None):
    require_perm(actor, "orders.edit")
    order = form.instance
    if order.is_void:
        raise OrderError("A cancelled order cannot be changed.")
    changed = {f: [str(form.initial.get(f)), str(form.cleaned_data.get(f))] for f in form.changed_data}
    order.customer_name = form.cleaned_data["customer_name"]
    order.phone, order.location = form.cleaned_data.get("phone", ""), form.cleaned_data.get("location", "")
    form.save()
    if formset is not None:
        if not can_edit_lines(order):
            raise OrderError("Blocks have already been delivered, so the lines can no longer be changed.")
        # The order came from a prefetched query, so its line and payment caches are stale after saving: read it fresh.
        before = Order.objects.get(pk=order.pk).total
        formset.save()
        fresh = Order.objects.get(pk=order.pk)
        if fresh.total != before:
            changed["total"] = [str(before), str(fresh.total)]
        if fresh.paid > fresh.total:
            raise OrderError(f"The order total ({fresh.total:,.2f}) would drop below what is already paid ({fresh.paid:,.2f}). Void a payment first.")
    if changed:
        audit.log(actor, "order.updated", target=order, detail=changed, request=request)
    return order, bool(changed)


@transaction.atomic
def cancel_order(actor, order, reason, request=None):
    require_perm(actor, "orders.cancel")
    if order.deliveries.filter(is_void=False).exists():
        raise OrderError("Blocks were delivered on this order. Void those deliveries first.")
    if order.payments.filter(is_void=False).exists():
        raise OrderError("This order has payments. Void them first, so the money is accounted for.")
    records.void(actor, order, reason, "orders.cancel", "order.cancelled", request=request)


@transaction.atomic
def add_payment(actor, order, form, request=None):
    require_perm(actor, "payments.add")
    if order.is_void:
        raise OrderError("This order is cancelled.")
    d = form.cleaned_data
    return _add_payment(actor, order, d["amount"], d["method"], d["reference"], d["date"], request)


@transaction.atomic
def void_payment(actor, payment, reason, request=None):
    records.void(actor, payment, reason, "orders.cancel", "payment.voided", request=request)


def credit_gate(actor, order):
    """Blocks may leave with money still owing only if the user may approve credit."""
    if order.balance > 0 and not has_perm_code(actor, "orders.approve_credit"):
        raise OrderError(f"This order still owes {order.balance:,.2f}. Take the payment first, or ask someone allowed to approve credit.")


def _deliver(actor, order, date, notes, qty, request):
    """Record blocks leaving against an order. qty = [(order_line, how_many)]. Returns (delivery, warnings)."""
    credit_gate(actor, order)
    total = sum(n for _, n in qty)
    rate = Decimal(get_setting("delivery_payout_rate"))
    delivery = Delivery.objects.create(order=order, date=date, notes=notes, payout=(rate * total).quantize(Decimal("0.01")), created_by=actor)
    for line, n in qty:
        DeliveryLine.objects.create(delivery=delivery, order_line=line, quantity=n)
        stock.post(actor, line.product, -Decimal(n), StockMovement.DELIVERY, date, source=delivery)
    warnings = []
    below = stock.negative_products([l.product for l, _ in qty])
    if below:
        warnings.append("Stock is now below zero for " + ", ".join(below) + ". Check production and opening balances.")
    owed = Order.objects.get(pk=order.pk).balance
    if owed > 0:
        warnings.append(f"Delivered on credit: {owed:,.2f} is still owed.")
    audit.log(actor, "delivery.created", target=delivery, detail={"order": order.number, "blocks": total, "owed": str(owed)}, request=request)
    return delivery, warnings


@transaction.atomic
def create_delivery(actor, order, form, request=None):
    """Returns (delivery, warnings). Stock goes down now; below-zero stock is allowed but reported."""
    require_perm(actor, "deliveries.add")
    if order.is_void:
        raise OrderError("This order is cancelled.")
    qty = form.quantities()
    for line, n in qty:  # re-check against the live remaining, in case another delivery was just recorded
        if n > line.remaining:
            raise OrderError(f"Only {line.remaining} of {line.product.name} are left to deliver.")
    d = form.cleaned_data
    return _deliver(actor, order, d["date"], d["notes"], qty, request)


@transaction.atomic
def void_delivery(actor, delivery, reason, request=None):
    records.void(actor, delivery, reason, "deliveries.edit", "delivery.voided", request=request)
    stock.reverse_source(actor, delivery, reason="Delivery voided")


def timeline(order):
    """Everything that happened on an order, oldest first: [{at, text, by, bad}]."""
    ev = [{"at": order.created_at, "text": f"{order.kind_label} {order.number} recorded for {order.customer_name} ({order.blocks_ordered} blocks, {order.total:,.2f})",
           "by": getattr(order.created_by, "display_name", ""), "bad": False}]
    for p in order.payments.select_related("created_by", "voided_by", "receipt"):
        rc = f", receipt {p.receipt.number}" if hasattr(p, "receipt") else ""
        ev.append({"at": p.created_at, "text": f"Payment of {p.amount:,.2f} by {p.get_method_display().lower()}{rc}",
                   "by": getattr(p.created_by, "display_name", ""), "bad": False})
        if p.is_void:
            ev.append({"at": p.voided_at, "text": f"Payment of {p.amount:,.2f} voided: {p.void_reason}", "by": getattr(p.voided_by, "display_name", ""), "bad": True})
    for d in order.deliveries.select_related("created_by", "voided_by").prefetch_related("lines"):
        ev.append({"at": d.created_at, "text": f"Delivery of {d.blocks} blocks on {d.date:%d %b %Y}",
                   "by": getattr(d.created_by, "display_name", ""), "bad": False})
        if d.is_void:
            ev.append({"at": d.voided_at, "text": f"Delivery of {d.blocks} blocks voided: {d.void_reason}", "by": getattr(d.voided_by, "display_name", ""), "bad": True})
    if order.is_void:
        ev.append({"at": order.voided_at, "text": f"{order.kind_label} cancelled: {order.void_reason}", "by": getattr(order.voided_by, "display_name", ""), "bad": True})
    return sorted((e for e in ev if e["at"]), key=lambda e: e["at"])
