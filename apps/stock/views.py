from datetime import timedelta

from django.contrib import messages
from django.db.models import Q, Sum
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from apps.accounts.decorators import permission_required
from apps.accounts.services import has_perm_code
from apps.core import records
from apps.core.services import get_setting

from . import services
from .forms import AdjustForm
from .models import StockMovement
from apps.procurement.models import Purchase


def _source(request, m):
    """A link from a ledger row back to the record that caused it, when this user may open it."""
    if m.source_type == "purchase" and has_perm_code(request.user, "procurement.edit"):
        return {"label": "Purchase", "url": reverse("purchase_edit", args=[m.source_id])}
    if m.source_type == "productionrecord" and has_perm_code(request.user, "production.edit"):
        return {"label": "Production record", "url": reverse("production_edit", args=[m.source_id])}
    return {"label": {"purchase": "Purchase", "productionrecord": "Production record"}.get(m.source_type, ""), "url": ""}


@permission_required("stock.view")
def stock_overview(request):
    rows = services.levels()
    recent = list(StockMovement.objects.select_related("product")[:10])
    for m in recent:
        m.src = _source(request, m)
    days = int(request.GET["dust"]) if request.GET.get("dust") in ("7", "30", "90", "365") else 30
    dust = Purchase.objects.filter(product__role="quarry_dust", is_void=False, date__gte=timezone.localdate() - timedelta(days=days))
    dust_trips = dust.aggregate(t=Sum("quantity"))["t"] or 0
    return render(request, "stock/overview.html", {
        "dust_days": days, "dust_trips": dust_trips, "dust_buys": dust.count(), "dust_options": (7, 30, 90, 365),
        "blocks": [r for r in rows if r["product"].kind == "finished"], "raw": [r for r in rows if r["product"].kind == "raw"],
        "recent": recent, "can_adjust": has_perm_code(request.user, "stock.adjust"),
        "any_negative": any(r["negative"] for r in rows), "any_low": any(r["low"] for r in rows),
        "curing_days": get_setting("curing_days")})


@permission_required("stock.view")
def stock_history(request):
    date_from, date_to = records.default_range()
    date_from = records.parse_date(request.GET.get("from"), date_from)
    date_to = records.parse_date(request.GET.get("to"), date_to)
    qs = StockMovement.objects.select_related("product", "created_by").filter(date__range=(date_from, date_to))
    if request.GET.get("item", "").isdigit():
        qs = qs.filter(product_id=request.GET["item"])
    if request.GET.get("kind") in dict(StockMovement.KINDS):
        qs = qs.filter(kind=request.GET["kind"])
    rows = list(qs[:300])
    for m in rows:
        m.src = _source(request, m)
    from apps.masters.models import Product
    return render(request, "stock/history.html", {
        "rows": rows, "truncated": qs.count() > 300, "date_from": date_from, "date_to": date_to,
        "item_id": request.GET.get("item", ""), "kind": request.GET.get("kind", ""),
        "items": Product.objects.all(), "kinds": StockMovement.KINDS})


@permission_required("stock.adjust")
def stock_adjust(request):
    form = AdjustForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            services.adjust(request.user, d["product"], d["quantity"], d["kind"], d["reason"], d["date"], request=request)
        except services.StockError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, f"Stock of {d['product']} changed by {d['quantity']:+g}.")
            return redirect("stock_overview")
    return render(request, "stock/adjust.html", {"form": form})
