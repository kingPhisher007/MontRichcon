import json

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.decorators import permission_required
from apps.accounts.services import has_perm_code
from apps.core import records
from apps.masters.models import Product

from . import services
from .forms import DeliveryForm, LineFormSet, OrderForm, PaymentForm
from .models import Delivery, Order, Payment

PREFETCH = ("lines__product", "lines__delivery_lines__delivery", "payments")


def _orders(user):
    return records.visible_to(Order.objects.select_related("customer", "created_by").prefetch_related(*PREFETCH), user)


def _deliveries(user):
    qs = Delivery.objects.select_related("order", "created_by").prefetch_related("lines__order_line__product")
    return qs if has_perm_code(user, "records.view_all") else qs.filter(order__created_by=user)


# ---------------------------------------------------------------- orders

@permission_required("orders.view")
def order_list(request):
    today = timezone.localdate()
    first, _ = records.default_range()
    date_from = records.parse_date(request.GET.get("from"), first)
    date_to = records.parse_date(request.GET.get("to"), today)
    status = request.GET.get("status", "")
    kind = request.GET.get("kind", "") if request.GET.get("kind") in ("order", "sale") else ""
    q = request.GET.get("q", "").strip()
    qs = _orders(request.user).filter(date__range=(date_from, date_to))
    if kind:
        qs = qs.filter(kind=kind)
    if q:
        from django.db.models import Q
        qs = qs.filter(Q(customer_name__icontains=q) | Q(number__icontains=q) | Q(phone__icontains=q))
    rows = list(qs)
    live = [o for o in rows if not o.is_void]
    shown = {"owing": [o for o in live if o.balance > 0], "todeliver": [o for o in live if o.blocks_left > 0],
             "done": [o for o in live if o.balance <= 0 and o.blocks_left <= 0], "cancelled": [o for o in rows if o.is_void]}.get(status, [o for o in rows if not o.is_void])

    if request.GET.get("export") == "csv":
        if not has_perm_code(request.user, "orders.export"):
            raise PermissionDenied
        return records.csv_response(
            f"orders-{date_from}-{date_to}.csv", ["Number", "Date", "Customer", "Phone", "Location", "Blocks", "Delivered", "Total", "Paid", "Balance", "Cancelled"],
            [(o.number, o.date, o.customer_name, o.phone, o.location, o.blocks_ordered, o.blocks_delivered, o.total, o.paid, o.balance, "yes" if o.is_void else "") for o in shown])

    left = {}
    for o in live:
        for l in o.lines.all():
            if l.remaining > 0:
                left[l.product.short_label] = left.get(l.product.short_label, 0) + l.remaining
    ctx = {
        "rows": shown, "date_from": date_from, "date_to": date_to, "status": status, "kind": kind, "q": q,
        "n_orders": len(live), "value": sum(o.total for o in live), "collected": sum(o.paid for o in live),
        "owed": sum(o.balance for o in live if o.balance > 0), "owing_n": sum(1 for o in live if o.balance > 0),
        "blocks_left": sum(left.values()), "left_bars": records.hbars(left.items()),
        "can_add": has_perm_code(request.user, "orders.add"), "can_export": has_perm_code(request.user, "orders.export"),
        "query": request.GET.urlencode(),
    }
    return render(request, "orders/list.html", ctx)


def _form_kwargs(user):
    return {"can_change_price": has_perm_code(user, "orders.change_price")}


@permission_required("orders.add")
def order_add(request):
    pay_ok = has_perm_code(request.user, "payments.add")
    form = OrderForm(request.POST or None, with_payment=pay_ok, can_sell=has_perm_code(request.user, "deliveries.add"))
    formset = LineFormSet(request.POST or None, form_kwargs=_form_kwargs(request.user))
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        try:
            order = services.create_order(request.user, form, formset, request=request)
        except services.OrderError as exc:
            messages.error(request, str(exc))
        else:
            fresh = Order.objects.get(pk=order.pk)
            what = "Sale" if fresh.is_sale else "Order"
            tail = " Blocks delivered and stock updated." if fresh.is_sale else ""
            if fresh.balance > 0:
                messages.success(request, f"{what} {fresh.number} recorded. {fresh.balance:,.2f} still to pay.{tail}")
            else:
                messages.success(request, f"{what} {fresh.number} recorded and paid in full.{tail}")
            for w in getattr(order, "sale_warnings", []):
                messages.warning(request, w)
            return redirect("order_detail", pk=order.pk)
    return render(request, "orders/form.html", {"form": form, "formset": formset, "obj": None, "lines_editable": True,
                                                "prices": _prices(), "can_change_price": has_perm_code(request.user, "orders.change_price")})


def _prices():
    return json.dumps({p.pk: str(p.selling_price) for p in Product.objects.filter(kind="finished") if p.selling_price is not None})


@permission_required("orders.view")
def order_detail(request, pk):
    order = get_object_or_404(_orders(request.user), pk=pk)
    user = request.user
    pay_form = PaymentForm(order=order) if has_perm_code(user, "payments.add") and not order.is_void and order.balance > 0 else None
    ctx = {
        "o": order, "pay_form": pay_form,
        "deliveries": order.deliveries.prefetch_related("lines__order_line__product"),
        "can_edit": has_perm_code(user, "orders.edit") and not order.is_void,
        "can_cancel": has_perm_code(user, "orders.cancel") and not order.is_void,
        "can_deliver": has_perm_code(user, "deliveries.add") and not order.is_void and order.blocks_left > 0,
        "can_void_delivery": has_perm_code(user, "deliveries.edit"),
        "can_void_payment": has_perm_code(user, "orders.cancel"),
        "show_payout": has_perm_code(user, "reports.view_costs"),
        "can_see_receipts": has_perm_code(user, "receipts.view"),
        "timeline": services.timeline(order),
        "credit_blocked": order.balance > 0 and not has_perm_code(user, "orders.approve_credit"),
    }
    return render(request, "orders/detail.html", ctx)


@permission_required("orders.edit")
def order_edit(request, pk):
    order = get_object_or_404(_orders(request.user), pk=pk)
    lines_editable = services.can_edit_lines(order) and not order.is_void
    form = OrderForm(request.POST or None, instance=order)
    formset = LineFormSet(request.POST or None, instance=order, form_kwargs=_form_kwargs(request.user)) if lines_editable else None
    if request.method == "POST" and not order.is_void and form.is_valid() and (formset is None or formset.is_valid()):
        try:
            _, changed = services.update_order(request.user, form, formset, request=request)
        except services.OrderError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, "Order saved." if changed else "Nothing changed.")
            return redirect("order_detail", pk=order.pk)
    return render(request, "orders/form.html", {"form": form, "formset": formset, "obj": order, "lines_editable": lines_editable,
                                                "prices": _prices(), "can_change_price": has_perm_code(request.user, "orders.change_price")})


@require_POST
@permission_required("payments.add")
def order_pay(request, pk):
    order = get_object_or_404(_orders(request.user), pk=pk)
    form = PaymentForm(request.POST, order=order)
    if form.is_valid():
        try:
            p = services.add_payment(request.user, order, form, request=request)
            order = Order.objects.get(pk=order.pk)  # the earlier copy has stale payment totals
            messages.success(request, f"Payment of {p.amount:,.2f} recorded. " + ("Paid in full." if order.balance <= 0 else f"{order.balance:,.2f} still to pay."))
        except services.OrderError as exc:
            messages.error(request, str(exc))
    else:
        messages.error(request, " ".join(e for errs in form.errors.values() for e in errs) or "Check the payment details.")
    return redirect("order_detail", pk=pk)


@require_POST
@permission_required("orders.cancel")
def order_cancel(request, pk):
    order = get_object_or_404(_orders(request.user), pk=pk)
    try:
        services.cancel_order(request.user, order, request.POST.get("reason"), request=request)
        messages.success(request, "Order cancelled. It stays in the list, marked cancelled.")
    except (services.OrderError, records.VoidError) as exc:
        messages.error(request, str(exc))
    return redirect("order_detail", pk=pk)


@require_POST
@permission_required("orders.cancel")
def payment_void(request, pk):
    payment = get_object_or_404(Payment.objects.filter(order__in=_orders(request.user)), pk=pk)
    try:
        services.void_payment(request.user, payment, request.POST.get("reason"), request=request)
        messages.success(request, "Payment voided. It stays on the order, marked void.")
    except records.VoidError as exc:
        messages.error(request, str(exc))
    return redirect("order_detail", pk=payment.order_id)


# ------------------------------------------------------------ deliveries

@permission_required("deliveries.view")
def delivery_list(request):
    today = timezone.localdate()
    first, _ = records.default_range()
    date_from = records.parse_date(request.GET.get("from"), first)
    date_to = records.parse_date(request.GET.get("to"), today)
    qs = _deliveries(request.user).filter(date__range=(date_from, date_to))
    q = request.GET.get("q", "").strip()
    if q:
        from django.db.models import Q
        qs = qs.filter(Q(order__customer_name__icontains=q) | Q(order__number__icontains=q))
    show_void = request.GET.get("void") == "1"
    rows = list(qs)
    live = [d for d in rows if not d.is_void]
    if not show_void:
        rows = live
    by_day = {}
    for d in live:
        by_day[d.date] = by_day.get(d.date, 0) + d.blocks
    days = sorted(by_day)[-14:]
    bars, top = records.bar_geometry([(d.strftime("%d"), by_day[d], f"{d:%a %d %b}: {by_day[d]} blocks") for d in days])
    by_product = {}
    for d in live:
        for l in d.lines.all():
            by_product[l.order_line.product.short_label] = by_product.get(l.order_line.product.short_label, 0) + l.quantity
    ctx = {
        "rows": rows, "date_from": date_from, "date_to": date_to, "q": q, "show_void": show_void,
        "blocks": sum(d.blocks for d in live), "count": len(live), "bars": bars, "top": top, "days_n": len(days),
        "today_blocks": by_day.get(today, 0), "by_product": records.hbars(by_product.items()),
        "payout": sum(d.payout for d in live), "show_payout": has_perm_code(request.user, "reports.view_costs"),
        "can_add": has_perm_code(request.user, "deliveries.add"),
    }
    return render(request, "deliveries/list.html", ctx)


@permission_required("deliveries.add")
def delivery_pick(request):
    """Choose which order the delivery is for: orders with blocks still to go."""
    q = request.GET.get("q", "").strip()
    rows = [o for o in _orders(request.user).filter(is_void=False) if o.blocks_left > 0]
    if q:
        rows = [o for o in rows if q.lower() in o.customer_name.lower() or q.lower() in o.number.lower()]
    return render(request, "deliveries/pick.html", {"rows": rows, "q": q})


@permission_required("deliveries.add")
def order_deliver(request, pk):
    order = get_object_or_404(_orders(request.user), pk=pk)
    if order.is_void or order.blocks_left <= 0:
        messages.error(request, "Nothing is left to deliver on this order.")
        return redirect("order_detail", pk=pk)
    form = DeliveryForm(request.POST or None, order=order)
    if request.method == "POST" and form.is_valid():
        try:
            delivery, warnings = services.create_delivery(request.user, order, form, request=request)
        except services.OrderError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, f"Delivery recorded: {delivery.blocks} blocks for {order.customer_name}. Stock updated.")
            for w in warnings:
                messages.warning(request, w)
            return redirect("order_detail", pk=pk)
    return render(request, "deliveries/form.html", {"form": form, "o": order,
                                                    "credit_blocked": order.balance > 0 and not has_perm_code(request.user, "orders.approve_credit")})


@permission_required("deliveries.view")
def delivery_detail(request, pk):
    d = get_object_or_404(_deliveries(request.user), pk=pk)
    return render(request, "deliveries/detail.html", {"d": d, "can_void": has_perm_code(request.user, "deliveries.edit"),
                                                      "show_payout": has_perm_code(request.user, "reports.view_costs"), "obj": d,
                                                      "can_note": has_perm_code(request.user, "deliveries.view") and has_perm_code(request.user, "receipts.view") and not d.is_void,
                                                      "note_number": f"DN-{d.pk:04d}"})


@require_POST
@permission_required("deliveries.edit")
def delivery_void(request, pk):
    d = get_object_or_404(_deliveries(request.user), pk=pk)
    try:
        services.void_delivery(request.user, d, request.POST.get("reason"), request=request)
        messages.success(request, "Delivery voided and the blocks are back in stock.")
    except records.VoidError as exc:
        messages.error(request, str(exc))
    return redirect("delivery_detail", pk=pk)
