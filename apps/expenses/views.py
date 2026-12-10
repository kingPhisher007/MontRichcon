from datetime import timedelta

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.decorators import permission_required
from apps.accounts.services import has_perm_code
from apps.core import records
from apps.masters.models import ExpenseCategory

from . import services
from .forms import ExpenseForm
from .models import Expense


def _visible(user):
    return records.visible_to(Expense.objects.select_related("category", "created_by"), user)


def _total(qs):
    return qs.aggregate(t=Sum("amount"))["t"] or 0


def _weekly(user, weeks=8):
    today = timezone.localdate()
    this_week = records.week_start(today)
    starts = [this_week - timedelta(weeks=i) for i in range(weeks - 1, -1, -1)]
    live = _visible(user).filter(is_void=False, date__gte=starts[0])
    totals = {s: 0 for s in starts}
    for d, amt in live.values_list("date", "amount"):
        totals[records.week_start(d)] += amt
    items = [(s.strftime("%d %b"), totals[s], f"Week of {s:%d %b}: {totals[s]:,.2f}") for s in starts]
    bars, top = records.bar_geometry(items)
    return {"bars": bars, "top": top, "total": sum(totals.values())}


@permission_required("expenses.view")
def expense_list(request):
    today = timezone.localdate()
    month_first, _ = records.month_range()
    first, _ = records.default_range()
    date_from = records.parse_date(request.GET.get("from"), first)
    date_to = records.parse_date(request.GET.get("to"), today)
    qs = _visible(request.user).filter(date__range=(date_from, date_to))
    if request.GET.get("category", "").isdigit():
        qs = qs.filter(category_id=request.GET["category"])
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(description__icontains=q)
    show_void = request.GET.get("void") == "1"
    live = qs.filter(is_void=False)
    if not show_void:
        qs = live

    if request.GET.get("export") == "csv":
        if not has_perm_code(request.user, "expenses.export"):
            raise PermissionDenied
        return records.csv_response(
            f"expenses-{date_from}-{date_to}.csv", ["Date", "Category", "Description", "Amount", "Paid by", "Void", "Void reason"],
            [(e.date, e.category, e.description, e.amount, e.paid_by, "yes" if e.is_void else "", e.void_reason) for e in qs])

    mine = _visible(request.user).filter(is_void=False)
    ctx = {
        "rows": qs, "date_from": date_from, "date_to": date_to, "q": q, "show_void": show_void,
        "category_id": request.GET.get("category", ""), "categories": ExpenseCategory.objects.all(),
        "range_total": _total(live), "count": live.count(),
        "today_total": _total(mine.filter(date=today)),
        "week_total": _total(mine.filter(date__gte=records.week_start(today))),
        "month_total": _total(mine.filter(date__gte=month_first)),
        "by_category": records.hbars((r["category__name"], r["t"]) for r in live.values("category__name").annotate(t=Sum("amount"))),
        "weekly": _weekly(request.user),
        "can_add": has_perm_code(request.user, "expenses.add"), "can_edit": has_perm_code(request.user, "expenses.edit"),
        "can_export": has_perm_code(request.user, "expenses.export"),
        "query": request.GET.urlencode(),
    }
    return render(request, "expenses/list.html", ctx)


@permission_required("expenses.add")
def expense_add(request):
    form = ExpenseForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        e = services.create(request.user, form, request=request)
        messages.success(request, f"Expense recorded: {e.category}, {e.amount:,.2f}.")
        return redirect("expense_list")
    return render(request, "expenses/form.html", {"form": form, "obj": None})


@permission_required("expenses.edit")
def expense_edit(request, pk):
    obj = get_object_or_404(_visible(request.user), pk=pk)
    form = ExpenseForm(request.POST or None, instance=obj, user=request.user)
    if request.method == "POST" and not obj.is_void and form.is_valid():
        _, changed = services.update(request.user, form, request=request)
        messages.success(request, "Expense saved." if changed else "Nothing changed.")
        return redirect("expense_list")
    return render(request, "expenses/form.html", {"form": form, "obj": obj, "can_void": has_perm_code(request.user, "expenses.delete")})


@require_POST
@permission_required("expenses.delete")
def expense_void(request, pk):
    obj = get_object_or_404(_visible(request.user), pk=pk)
    try:
        services.void(request.user, obj, request.POST.get("reason"), request=request)
        messages.success(request, "Expense voided. It stays in the list and no longer counts in totals.")
        return redirect("expense_list")
    except records.VoidError as exc:
        messages.error(request, str(exc))
        return redirect("expense_edit", pk=pk)
