from datetime import timedelta

from django.contrib import messages
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.decorators import permission_required
from apps.accounts.services import has_perm_code
from apps.core import records
from apps.masters.models import Machine, Product
from apps.stock import services as stock

from . import services
from .forms import DowntimeForm, ProductionForm
from .models import REASONS, MachineDay, ProductionRecord

REASON_LABEL = dict(REASONS)
DAYS = 14


def _yield(good, bags):
    return round(good / float(bags), 1) if bags else None


def _board(today):
    """Machines x last 14 days. A day is Worked (production recorded), Did not work, Worked with lost time,
    or Not entered. Not entered is shown, never hidden: a blank day is a gap someone should fill."""
    days = [today - timedelta(days=i) for i in range(DAYS - 1, -1, -1)]
    machines = list(Machine.objects.filter(is_active=True))
    worked = set(ProductionRecord.objects.filter(is_void=False, date__gte=days[0]).values_list("date", "machine_id"))
    lost = {(d.date, d.machine_id): d for d in MachineDay.objects.filter(is_void=False, date__gte=days[0])}
    rows = []
    for m in machines:
        cells, n_work, n_down, n_blank = [], 0, 0, 0
        for d in days:
            md = lost.get((d, m.pk))
            if md and md.status == MachineDay.DOWN:
                kind, text = "down", f"Did not work: {md.get_reason_display()}"
                n_down += 1
            elif (d, m.pk) in worked or md:
                kind = "partial" if md else "worked"
                text = "Worked" if not md else f"Worked, lost {md.hours_lost:g} h: {md.get_reason_display()}"
                n_work += 1
            else:
                kind, text = "blank", "Not entered"
                n_blank += 1
            cells.append({"kind": kind, "text": f"{d:%a %d %b}: {text}"})
        rows.append({"machine": m, "cells": cells, "worked": n_work, "down": n_down, "blank": n_blank})
    return {"days": days, "rows": rows}


def _daily_output(today):
    start = today - timedelta(days=DAYS - 1)
    per_day = {start + timedelta(days=i): 0 for i in range(DAYS)}
    for d, n in ProductionRecord.objects.filter(is_void=False, date__gte=start).values_list("date", "good_blocks"):
        per_day[d] += n
    items = [(f"{d:%d}", n, f"{d:%a %d %b}: {n:,} good blocks") for d, n in per_day.items()]
    bars, top = records.bar_geometry(items, chart_h=96)
    for i, b in enumerate(bars):
        if i % 2 == 1 and i != len(bars) - 1:
            b["label"] = ""
    return {"bars": bars, "top": top, "total": sum(per_day.values())}


@permission_required("production.view")
def production_list(request):
    today = timezone.localdate()
    date_from, date_to = records.default_range(today)
    date_from = records.parse_date(request.GET.get("from"), date_from)
    date_to = records.parse_date(request.GET.get("to"), date_to)
    qs = ProductionRecord.objects.select_related("machine", "product").filter(date__range=(date_from, date_to))
    if request.GET.get("machine", "").isdigit():
        qs = qs.filter(machine_id=request.GET["machine"])
    if request.GET.get("product", "").isdigit():
        qs = qs.filter(product_id=request.GET["product"])
    show_void = request.GET.get("void") == "1"
    live = qs.filter(is_void=False)
    if not show_void:
        qs = live

    t = live.aggregate(good=Sum("good_blocks"), rej=Sum("rejected_blocks"), bags=Sum("cement_bags"), trips=Sum("dust_trips"))
    good, rej, bags, trips = (t["good"] or 0), (t["rej"] or 0), (t["bags"] or 0), (t["trips"] or 0)
    per_machine = []
    for r in live.values("machine__name").annotate(good=Sum("good_blocks"), rej=Sum("rejected_blocks"), bags=Sum("cement_bags"), days=Count("date", distinct=True)).order_by("machine__name"):
        per_machine.append({"name": r["machine__name"], "good": r["good"], "rej": r["rej"], "bags": r["bags"], "days": r["days"], "yield": _yield(r["good"], r["bags"])})
    reasons = records.hbars((REASON_LABEL[r["reason"]], r["n"]) for r in
                            MachineDay.objects.filter(is_void=False, date__range=(date_from, date_to)).values("reason").annotate(n=Count("id")))
    ctx = {
        "rows": qs, "date_from": date_from, "date_to": date_to, "show_void": show_void,
        "machine_id": request.GET.get("machine", ""), "product_id": request.GET.get("product", ""),
        "machines": Machine.objects.all(), "products": Product.objects.filter(kind=Product.FINISHED),
        "good": good, "rejected": rej, "reject_pct": round(100 * rej / (good + rej), 1) if (good + rej) else None,
        "bags": bags, "trips": trips, "yield": _yield(good, bags),
        "per_machine": per_machine, "output_bars": records.hbars((m["name"], m["good"]) for m in per_machine), "reasons": reasons,
        "board": _board(today), "daily": _daily_output(today),
        "can_add": has_perm_code(request.user, "production.add"), "can_edit": has_perm_code(request.user, "production.edit"),
    }
    return render(request, "production/list.html", ctx)


def _warn_negative(request, products):
    names = stock.negative_products(products)
    if names:
        messages.warning(request, f"Stock of {', '.join(names)} is now below zero. Check that all purchases and opening balances are recorded.")


@permission_required("production.add")
def production_add(request):
    form = ProductionForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        rec = services.create_production(request.user, form, request=request)
        messages.success(request, f"Recorded {rec.good_blocks:,} {rec.product} on {rec.machine}. They are curing until {rec.date + timedelta(days=int(stock.get_setting('curing_days'))):%d %b}.")
        _warn_negative(request, [stock.raw_product("cement"), stock.raw_product("quarry_dust")])
        return redirect("production_list")
    return render(request, "production/form.html", {"form": form, "obj": None})


@permission_required("production.edit")
def production_edit(request, pk):
    obj = get_object_or_404(ProductionRecord, pk=pk)
    form = ProductionForm(request.POST or None, instance=obj, user=request.user)
    if request.method == "POST" and not obj.is_void and form.is_valid():
        _, changed = services.update_production(request.user, form, request=request)
        messages.success(request, "Production record saved." if changed else "Nothing changed.")
        _warn_negative(request, [stock.raw_product("cement"), stock.raw_product("quarry_dust")])
        return redirect("production_list")
    return render(request, "production/form.html", {"form": form, "obj": obj, "can_void": has_perm_code(request.user, "production.delete")})


@require_POST
@permission_required("production.delete")
def production_void(request, pk):
    obj = get_object_or_404(ProductionRecord, pk=pk)
    try:
        services.void_production(request.user, obj, request.POST.get("reason"), request=request)
        messages.success(request, "Production record voided. Its stock changes were undone.")
        return redirect("production_list")
    except records.VoidError as exc:
        messages.error(request, str(exc))
        return redirect("production_edit", pk=pk)


@permission_required("production.view")
def downtime_list(request):
    today = timezone.localdate()
    date_from, date_to = records.default_range(today)
    date_from = records.parse_date(request.GET.get("from"), date_from)
    date_to = records.parse_date(request.GET.get("to"), date_to)
    qs = MachineDay.objects.select_related("machine").filter(date__range=(date_from, date_to))
    if request.GET.get("machine", "").isdigit():
        qs = qs.filter(machine_id=request.GET["machine"])
    show_void = request.GET.get("void") == "1"
    if not show_void:
        qs = qs.filter(is_void=False)
    live = qs.filter(is_void=False)
    return render(request, "production/downtime_list.html", {
        "rows": qs, "date_from": date_from, "date_to": date_to, "show_void": show_void, "machine_id": request.GET.get("machine", ""),
        "machines": Machine.objects.all(), "days_down": live.filter(status=MachineDay.DOWN).count(),
        "hours_lost": live.aggregate(h=Sum("hours_lost"))["h"] or 0,
        "can_add": has_perm_code(request.user, "production.add"), "can_edit": has_perm_code(request.user, "production.edit")})


@permission_required("production.add")
def downtime_add(request):
    initial = {}
    if request.GET.get("machine", "").isdigit():
        initial["machine"] = request.GET["machine"]
    if request.GET.get("date"):
        initial["date"] = records.parse_date(request.GET["date"], timezone.localdate())
    form = DowntimeForm(request.POST or None, initial=initial, user=request.user)
    if request.method == "POST" and form.is_valid():
        services.create_downtime(request.user, form, request=request)
        messages.success(request, "Downtime recorded.")
        return redirect("downtime_list")
    return render(request, "production/downtime_form.html", {"form": form, "obj": None})


@permission_required("production.edit")
def downtime_edit(request, pk):
    obj = get_object_or_404(MachineDay, pk=pk)
    form = DowntimeForm(request.POST or None, instance=obj, user=request.user)
    if request.method == "POST" and not obj.is_void and form.is_valid():
        _, changed = services.update_downtime(request.user, form, request=request)
        messages.success(request, "Downtime saved." if changed else "Nothing changed.")
        return redirect("downtime_list")
    return render(request, "production/downtime_form.html", {"form": form, "obj": obj, "can_void": has_perm_code(request.user, "production.delete")})


@require_POST
@permission_required("production.delete")
def downtime_void(request, pk):
    obj = get_object_or_404(MachineDay, pk=pk)
    try:
        services.void_downtime(request.user, obj, request.POST.get("reason"), request=request)
        messages.success(request, "Downtime voided.")
        return redirect("downtime_list")
    except records.VoidError as exc:
        messages.error(request, str(exc))
        return redirect("downtime_edit", pk=pk)
