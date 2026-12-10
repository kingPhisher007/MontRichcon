from django.contrib import messages
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.decorators import permission_required
from apps.accounts.services import has_perm_code
from apps.core import records
from apps.masters.models import Product, Supplier

from . import services
from .forms import PurchaseForm
from .models import Purchase


def _visible(user):
    return records.visible_to(Purchase.objects.select_related("supplier", "product", "created_by"), user)


def _price_history(user):
    cards = []
    for product in Product.objects.filter(kind=Product.RAW, is_active=True).order_by("name"):
        rows = list(_visible(user).filter(product=product, is_void=False).order_by("-date", "-id")[:8])
        rows.reverse()
        latest = rows[-1] if rows else None
        prev = rows[-2] if len(rows) > 1 else None
        change = None
        if latest and prev and prev.unit_price:
            change = round(float((latest.unit_price - prev.unit_price) / prev.unit_price) * 100, 1)
        cards.append({"product": product, "latest": latest, "change": change, "change_abs": abs(change) if change is not None else None, "n": len(rows),
                      "spark": records.sparkline([r.unit_price for r in rows])})
    return cards


@permission_required("procurement.view")
def purchase_list(request):
    first, today = records.default_range()
    date_from = records.parse_date(request.GET.get("from"), first)
    date_to = records.parse_date(request.GET.get("to"), today)
    qs = _visible(request.user).filter(date__range=(date_from, date_to))
    if request.GET.get("supplier", "").isdigit():
        qs = qs.filter(supplier_id=request.GET["supplier"])
    if request.GET.get("item", "").isdigit():
        qs = qs.filter(product_id=request.GET["item"])
    show_void = request.GET.get("void") == "1"
    live = qs.filter(is_void=False)
    if not show_void:
        qs = live

    if request.GET.get("export") == "csv":
        if not has_perm_code(request.user, "procurement.export"):
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        return records.csv_response(
            f"purchases-{date_from}-{date_to}.csv",
            ["Date", "Supplier", "Item", "Quantity", "Unit price", "Total", "Received by", "Paid by", "Reference", "Notes", "Void", "Void reason"],
            [(p.date, p.supplier, p.product, p.quantity, p.unit_price, p.total, p.received_by, p.get_payment_method_display(),
              p.reference, p.notes, "yes" if p.is_void else "", p.void_reason) for p in qs])

    per_item = list(live.values("product__name", "product__unit").annotate(qty=Sum("quantity"), spend=Sum("total"), n=Count("id")).order_by("product__name"))
    spend = sum((r["spend"] for r in per_item), 0)
    by_supplier = records.hbars((r["supplier__name"], r["spend"]) for r in live.values("supplier__name").annotate(spend=Sum("total")))
    ctx = {
        "rows": qs, "date_from": date_from, "date_to": date_to, "show_void": show_void,
        "supplier_id": request.GET.get("supplier", ""), "item_id": request.GET.get("item", ""),
        "suppliers": Supplier.objects.all(), "items": Product.objects.filter(kind=Product.RAW),
        "per_item": per_item, "spend": spend, "by_supplier": by_supplier, "history": _price_history(request.user),
        "can_add": has_perm_code(request.user, "procurement.add"), "can_edit": has_perm_code(request.user, "procurement.edit"),
        "can_export": has_perm_code(request.user, "procurement.export"),
        "query": request.GET.urlencode(),
    }
    return render(request, "procurement/list.html", ctx)


@permission_required("procurement.add")
def purchase_add(request):
    form = PurchaseForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        p = services.create(request.user, form, request=request)
        messages.success(request, f"Purchase recorded: {p.product} x {p.quantity:g}, {p.total:,.2f} in total.")
        return redirect("purchase_list")
    return render(request, "procurement/form.html", {"form": form, "obj": None})


@permission_required("procurement.edit")
def purchase_edit(request, pk):
    obj = get_object_or_404(_visible(request.user), pk=pk)
    form = PurchaseForm(request.POST or None, instance=obj, user=request.user)
    if request.method == "POST" and not obj.is_void and form.is_valid():
        _, changed = services.update(request.user, form, request=request)
        messages.success(request, "Purchase saved." if changed else "Nothing changed.")
        return redirect("purchase_list")
    return render(request, "procurement/form.html", {
        "form": form, "obj": obj, "can_void": has_perm_code(request.user, "procurement.delete")})


@require_POST
@permission_required("procurement.delete")
def purchase_void(request, pk):
    obj = get_object_or_404(_visible(request.user), pk=pk)
    try:
        services.void(request.user, obj, request.POST.get("reason"), request=request)
        messages.success(request, "Purchase voided. It stays in the list and no longer counts in totals.")
        return redirect("purchase_list")
    except records.VoidError as exc:
        messages.error(request, str(exc))
        return redirect("purchase_edit", pk=pk)
