from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone

from apps.accounts.decorators import admin_required
from apps.accounts.services import has_perm_code
from apps.audit.models import AuditLog
from apps.masters.models import Customer, Driver, Machine, Product, Supplier, Vehicle
from apps.masters.registry import BY_KEY
from apps.stock import services as stock_services

from . import services
from .models import FeatureFlag
from .registry import BUILD_STEPS, FEATURES, SETTINGS


def _activity(days=14):
    """Audit entries per day for the last `days` days, as ready-to-draw bars (SVG 560x150)."""
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    counts = {start + timedelta(days=i): 0 for i in range(days)}
    for ts in AuditLog.objects.filter(timestamp__date__gte=start).values_list("timestamp", flat=True):
        d = timezone.localtime(ts).date()
        if d in counts:
            counts[d] += 1
    top = max(counts.values()) or 1
    slot, chart_h, base = 560 / days, 100, 118
    bars = []
    for i, (d, n) in enumerate(counts.items()):
        h = max(3, round(chart_h * n / top)) if n else 3
        bars.append({"x": round(i * slot + 6, 1), "w": round(slot - 12, 1), "y": base - h, "h": h, "n": n, "zero": n == 0,
                     "day": d.strftime("%a %d %b"), "tick": d.strftime("%d") if i % 2 == 0 or i == days - 1 else ""})
    return {"bars": bars, "top": top, "total": sum(counts.values())}


@login_required
def home(request):
    user = request.user
    ctx = {"quick": [(label, name, icon) for label, name, perm, icon in (
        ("New order or sale", "order_add", "orders.add", "plus"), ("Record delivery", "delivery_pick", "deliveries.add", "truck"),
        ("Record production", "production_add", "production.add", "layers"), ("Record purchase", "purchase_add", "procurement.add", "cart"),
        ("Record expense", "expense_add", "expenses.add", "wallet")) if has_perm_code(user, perm)]}
    if has_perm_code(user, "reports.view"):
        from apps.reports import services as report_services
        ctx["today"] = report_services.today_tiles(timezone.localdate())
    products = list(Product.objects.filter(is_active=True))
    blocks = {(p.size_inches, p.block_type): p for p in products if p.kind == "finished"}
    if has_perm_code(user, "products.view"):
        ctx["matrix"] = [
            {"size": size, "cells": [{"kind": kind, "p": blocks.get((size, kind))} for kind in ("hollow", "solid")]}
            for size in (4, 5, 6)
        ]
    ctx["machines"] = list(Machine.objects.all()) if has_perm_code(user, "production.view") else []
    tiles = []
    for key, model, label, sub in (
        ("product", Product, "Products", "active"), ("customer", Customer, "Customers", "active"),
        ("supplier", Supplier, "Suppliers", "active"),
    ):
        master = BY_KEY[key]
        if has_perm_code(user, master.view):
            tiles.append({"master": master, "label": label, "n": model.objects.filter(is_active=True).count(), "sub": sub})
    ctx["tiles"] = tiles
    if has_perm_code(user, "stock.view"):
        ctx["curing_days"] = services.get_setting("curing_days")
        ctx["stock_blocks"] = [r for r in stock_services.levels() if r["product"].kind == "finished"]
    if has_perm_code(user, "audit.view"):
        ctx["activity"] = _activity()
    if user.is_admin:
        ctx["steps"] = BUILD_STEPS
        ctx["steps_done"] = sum(1 for _, st in BUILD_STEPS if st == "done")
    return render(request, "core/home.html", ctx)


@admin_required
def settings_view(request):
    errors = {}
    if request.method == "POST":
        saved = 0
        for spec in SETTINGS:
            raw = request.POST.get(spec["key"], "")
            try:
                before = services.get_setting(spec["key"])
                after = services.set_setting(request.user, spec["key"], raw, request=request)
                saved += before != after
            except services.SettingError as exc:
                errors[spec["key"]] = str(exc)
        if errors:
            messages.error(request, "Some settings were not saved. See the messages below.")
        else:
            messages.success(request, "Settings saved." if saved else "Nothing changed.")
            return redirect("settings")
    rows = [{"spec": s, "value": request.POST.get(s["key"], services.get_setting(s["key"])) if errors else services.get_setting(s["key"]),
             "error": errors.get(s["key"])} for s in SETTINGS]
    return render(request, "core/settings.html", {"rows": rows})


@admin_required
def features_view(request):
    if request.method == "POST":
        key = request.POST.get("key")
        enabled = request.POST.get("enabled") == "1"
        try:
            services.set_feature(request.user, key, enabled, request=request)
            messages.success(request, "Plugin switched " + ("on." if enabled else "off."))
        except services.SettingError as exc:
            messages.error(request, str(exc))
        return redirect("features")
    on = set(FeatureFlag.objects.filter(enabled=True).values_list("key", flat=True))
    rows = [{"f": f, "on": f["key"] in on} for f in FEATURES]
    return render(request, "core/features.html", {"rows": rows})
