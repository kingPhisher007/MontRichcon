from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import permission_required
from apps.accounts.services import has_perm_code, uses_left
from apps.core import records
from apps.orders.views import _deliveries

from . import services
from .models import PrintLog, Receipt


def _receipts(user):
    qs = Receipt.objects.select_related("payment__order", "payment__created_by")
    return qs if has_perm_code(user, "records.view_all") else qs.filter(payment__order__created_by=user)


def _balance_after(receipt):
    """What the customer still owed straight after this payment."""
    order = receipt.payment.order
    paid = sum(p.amount for p in order.payments.all() if not p.is_void and p.pk <= receipt.payment_id)
    return order.total - paid, paid


@permission_required("receipts.view")
def receipt_list(request):
    q = request.GET.get("q", "").strip()
    qs = _receipts(request.user)
    if q:
        qs = qs.filter(Q(number__icontains=q) | Q(payment__order__customer_name__icontains=q) | Q(payment__order__number__icontains=q))
    rows = list(qs[:300])
    counts = dict(PrintLog.objects.filter(kind=PrintLog.RECEIPT, object_id__in=[r.pk for r in rows])
                  .values_list("object_id").annotate(n=Count("id")))
    for r in rows:
        r.print_count = counts.get(r.pk, 0)
    ctx = {"rows": rows, "q": q, "left_issue": uses_left(request.user, "receipts.issue"),
           "left_reprint": uses_left(request.user, "receipts.reprint")}
    return render(request, "receipts/list.html", ctx)


@permission_required("receipts.view")
def receipt_detail(request, pk):
    r = get_object_or_404(_receipts(request.user), pk=pk)
    balance, paid = _balance_after(r)
    allowed, label, left = services.can_print(request.user, PrintLog.RECEIPT, r.pk)
    ctx = {"r": r, "p": r.payment, "o": r.payment.order, "balance": balance, "paid_total": paid,
           "prints": PrintLog.objects.filter(kind=PrintLog.RECEIPT, object_id=r.pk).select_related("printed_by").order_by("copy_no"),
           "can_print": allowed and not r.is_void, "print_label": label, "left": left}
    return render(request, "receipts/detail.html", ctx)


@require_POST
@permission_required("receipts.view")
def receipt_print(request, pk):
    r = get_object_or_404(_receipts(request.user), pk=pk)
    try:
        copy = services.print_document(request.user, PrintLog.RECEIPT, r, request=request)
    except services.PrintError as exc:
        messages.error(request, str(exc))
        return redirect("receipt_detail", pk=r.pk)
    balance, paid = _balance_after(r)
    ctx = {"title": "Receipt", "number": r.number, "copy": copy, "r": r, "p": r.payment, "o": r.payment.order,
           "balance": balance, "paid_total": paid, "printed_by": request.user, "doc_date": r.payment.date}
    return render(request, "receipts/print_receipt.html", ctx)


@require_POST
@permission_required("deliveries.view")
def note_print(request, pk):
    d = get_object_or_404(_deliveries(request.user), pk=pk)
    try:
        copy = services.print_document(request.user, PrintLog.NOTE, d, request=request)
    except services.PrintError as exc:
        messages.error(request, str(exc))
        return redirect("delivery_detail", pk=d.pk)
    ctx = {"title": "Delivery note", "number": services.note_number(d), "copy": copy, "d": d, "o": d.order, "printed_by": request.user, "doc_date": d.date}
    return render(request, "receipts/print_note.html", ctx)
