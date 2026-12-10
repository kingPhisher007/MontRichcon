"""All stock changes go through here. Nothing else writes StockMovement rows."""
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.services import require_perm
from apps.audit import service as audit
from apps.core.services import get_setting
from apps.masters.models import Product

from .models import StockMovement


class StockError(ValueError):
    pass


def _lock(product):
    """Serialise changes to one product's stock (a real lock on PostgreSQL; SQLite ignores it)."""
    return Product.objects.select_for_update().get(pk=product.pk)


@transaction.atomic
def post(actor, product, quantity, kind, date, source=None, reason="", available_on=None):
    quantity = Decimal(quantity)
    if quantity == 0 or not product.track_stock:
        return None  # untracked items (quarry dust) are only counted when bought, not kept in stock
    _lock(product)
    return StockMovement.objects.create(
        product=product, date=date, quantity=quantity, kind=kind, reason=reason[:200], available_on=available_on,
        source_type=source._meta.model_name if source is not None else "", source_id=source.pk if source is not None else None,
        created_by=actor)


@transaction.atomic
def reverse_source(actor, source, reason="Record changed or voided"):
    """Undo every live movement that came from this record by adding opposite rows."""
    originals = StockMovement.objects.filter(source_type=source._meta.model_name, source_id=source.pk,
                                             reverses__isnull=True, reversal__isnull=True)
    for m in originals:
        _lock(m.product)
        StockMovement.objects.create(
            product=m.product, date=timezone.localdate(), quantity=-m.quantity, kind=StockMovement.REVERSAL, reverses=m,
            available_on=m.available_on, reason=reason[:200], source_type=m.source_type, source_id=m.source_id, created_by=actor)


def post_purchase(actor, purchase):
    post(actor, purchase.product, purchase.quantity, StockMovement.PURCHASE, purchase.date, source=purchase)


def raw_product(role):
    try:
        return Product.objects.get(role=role)
    except Product.DoesNotExist:
        return None


@transaction.atomic
def post_production(actor, rec):
    """Blocks made go into stock (curing first); cement and quarry dust used come out."""
    curing = int(get_setting("curing_days"))
    post(actor, rec.product, rec.good_blocks, StockMovement.PRODUCTION, rec.date, source=rec,
         available_on=rec.date + timedelta(days=curing))
    for role, qty in (("cement", rec.cement_bags), ("quarry_dust", rec.dust_trips)):
        product = raw_product(role)
        if product is not None and qty:
            post(actor, product, -Decimal(qty), StockMovement.USAGE, rec.date, source=rec)


@transaction.atomic
def adjust(actor, product, quantity, kind, reason, date=None, request=None):
    require_perm(actor, "stock.adjust")
    reason = (reason or "").strip()
    if len(reason) < 3:
        raise StockError("Give a reason (at least a few words).")
    if kind not in (StockMovement.OPENING, StockMovement.ADJUSTMENT):
        raise StockError("Choose opening balance or correction.")
    quantity = Decimal(quantity)
    if quantity == 0:
        raise StockError("The quantity cannot be zero.")
    if kind == StockMovement.OPENING and quantity < 0:
        raise StockError("An opening balance cannot be negative.")
    date = date or timezone.localdate()
    if date > timezone.localdate():
        raise StockError("The date cannot be in the future.")
    # Opening blocks are counted stock, already cured. Nothing is curing.
    m = post(actor, product, quantity, kind, date, reason=reason)
    audit.log(actor, f"stock.{kind}", target=product, detail={"quantity": str(quantity), "reason": reason}, request=request)
    return m


def levels():
    """Stock per product: on hand, curing, available, low-stock flag, next date blocks finish curing."""
    today = timezone.localdate()
    on_hand = {r["product_id"]: r["t"] for r in StockMovement.objects.values("product_id").annotate(t=Sum("quantity"))}
    curing, ready = {}, {}
    for r in (StockMovement.objects.filter(available_on__gt=today).values("product_id", "available_on").annotate(t=Sum("quantity"))):
        curing[r["product_id"]] = curing.get(r["product_id"], 0) + r["t"]
        if r["t"] > 0:
            cur = ready.get(r["product_id"])
            ready[r["product_id"]] = r["available_on"] if cur is None else min(cur, r["available_on"])
    rows = []
    for p in Product.objects.filter(track_stock=True):
        oh = on_hand.get(p.pk, Decimal("0"))
        if not p.is_active and oh == 0:
            continue
        cu = curing.get(p.pk, Decimal("0"))
        av = oh - cu
        rows.append({"product": p, "on_hand": oh, "curing": cu, "available": av, "next_ready": ready.get(p.pk),
                     "low": p.low_stock_level > 0 and av <= p.low_stock_level, "negative": oh < 0 or av < 0})
    top = max((r["on_hand"] for r in rows if r["on_hand"] > 0), default=0) or 1
    for r in rows:
        r["avail_pct"] = max(0, round(float(max(r["available"], 0) / top) * 100))
        r["curing_pct"] = max(0, round(float(max(r["curing"], 0) / top) * 100))
    return rows


def negative_products(products):
    """Names of products among `products` whose stock is now below zero (used to warn after a save)."""
    ids = {p.pk for p in products if p is not None}
    return [r["product"].name for r in levels() if r["product"].pk in ids and r["negative"]]
