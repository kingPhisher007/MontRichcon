"""The numbers behind the daily summary and the reports. Nothing here is typed in: every figure is added up from
payments, expenses, purchases, production and deliveries that are not void."""
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from django.db.models import Sum

from apps.core.services import get_setting
from apps.expenses.models import Expense
from apps.orders.models import Delivery, DeliveryLine, Order, Payment
from apps.procurement.models import Purchase
from apps.production.models import MachineDay, ProductionRecord
from apps.stock.models import StockMovement

ZERO = Decimal("0")
Q = Decimal("0.01")


def _sum(qs, field):
    return qs.aggregate(t=Sum(field))["t"] or ZERO


def pay_rates():
    return Decimal(get_setting("production_pay_per_block")), Decimal(get_setting("production_pay_per_bag"))


def production_pay(blocks, bags):
    per_block, per_bag = pay_rates()
    return (per_block * blocks + per_bag * bags).quantize(Q)


def pay_rule_is_set():
    return any(r > 0 for r in pay_rates())


def daily(d):
    """Everything for one day. Costs are included here; the view hides them from people without `reports.view_costs`."""
    pays = Payment.objects.filter(date=d, is_void=False)
    by_method = {label: _sum(pays.filter(method=code), "amount") for code, label in Payment.METHODS}
    received = sum(by_method.values(), ZERO)
    exp = Expense.objects.filter(date=d, is_void=False).select_related("category")
    by_cat = defaultdict(lambda: ZERO)
    for e in exp:
        by_cat[e.category.name] += e.amount
    bought = Purchase.objects.filter(date=d, is_void=False)
    bought_total = _sum(bought, "total")
    if bought_total:
        by_cat["Cement and quarry dust bought"] += bought_total
    spent = sum(by_cat.values(), ZERO)

    prod = list(ProductionRecord.objects.filter(date=d, is_void=False).select_related("machine", "product"))
    machines = defaultdict(lambda: {"good": 0, "rejected": 0, "bags": ZERO})
    for r in prod:
        m = machines[r.machine.name]
        m["good"] += r.good_blocks
        m["rejected"] += r.rejected_blocks
        m["bags"] += r.cement_bags
    days = {md.machine.name: md for md in MachineDay.objects.filter(date=d, is_void=False).select_related("machine")}
    machine_rows = []
    for name in sorted(set(machines) | set(days)):
        md = days.get(name)
        machine_rows.append({"name": name, **machines.get(name, {"good": 0, "rejected": 0, "bags": ZERO}),
                             "note": f"{md.get_status_display()}: {md.get_reason_display()}" if md else ""})
    good = sum(r.good_blocks for r in prod)
    bags = sum((r.cement_bags for r in prod), ZERO)
    prod_pay = production_pay(good, bags)

    dels = list(Delivery.objects.filter(date=d, is_void=False).select_related("order").prefetch_related("lines__order_line__product"))
    out_blocks = sum(x.blocks for x in dels)
    payout = sum((x.payout for x in dels), ZERO)
    labour = prod_pay + payout
    return {
        "date": d, "received": received, "by_method": by_method, "payments": pays.count(),
        "spent": spent, "by_category": dict(by_cat), "labour": labour, "production_pay": prod_pay, "delivery_payout": payout,
        "net": received - spent - labour,
        "good": good, "rejected": sum(r.rejected_blocks for r in prod), "bags": bags, "machines": machine_rows,
        "deliveries": dels, "out_blocks": out_blocks,
        "orders_made": Order.objects.filter(date=d, is_void=False).count(),
    }


def by_day(d1, d2):
    """Money and blocks per day between two dates: {date: figures}, only for days with something."""
    days = defaultdict(lambda: {"received": ZERO, "expenses": ZERO, "bought": ZERO, "good": 0, "bags": ZERO, "out": 0, "payout": ZERO})
    for p in Payment.objects.filter(date__range=(d1, d2), is_void=False):
        days[p.date]["received"] += p.amount
    for e in Expense.objects.filter(date__range=(d1, d2), is_void=False):
        days[e.date]["expenses"] += e.amount
    for p in Purchase.objects.filter(date__range=(d1, d2), is_void=False):
        days[p.date]["bought"] += p.total
    for r in ProductionRecord.objects.filter(date__range=(d1, d2), is_void=False):
        days[r.date]["good"] += r.good_blocks
        days[r.date]["bags"] += r.cement_bags
    for x in Delivery.objects.filter(date__range=(d1, d2), is_void=False).prefetch_related("lines"):
        days[x.date]["out"] += x.blocks
        days[x.date]["payout"] += x.payout
    for v in days.values():
        v["prod_pay"] = production_pay(v["good"], v["bags"])
        v["labour"] = v["prod_pay"] + v["payout"]
        v["net"] = v["received"] - v["expenses"] - v["bought"] - v["labour"]
    return dict(sorted(days.items()))


def today_tiles(d):
    pays = _sum(Payment.objects.filter(date=d, is_void=False), "amount")
    good = _sum(ProductionRecord.objects.filter(date=d, is_void=False), "good_blocks")
    out = sum(x.blocks for x in Delivery.objects.filter(date=d, is_void=False).prefetch_related("lines"))
    owed = sum((o.balance for o in Order.objects.filter(is_void=False).prefetch_related("lines", "payments") if o.balance > 0), ZERO)
    return {"received": pays, "good": good, "out": out, "owed": owed}


# ---------------------------------------------------------------- reports
# Each report: f(d1, d2) -> {"columns": [(label, kind)], "rows": [[...]], "totals": [...] or None, "summary": [(label, value)], "bars": [(label, value)]}
# kind: text | int | money | dec

def _date(d):
    return d.strftime("%d %b %Y")


def r_sales(d1, d2):
    rows, by = [], defaultdict(lambda: ZERO)
    qs = Payment.objects.filter(date__range=(d1, d2), is_void=False).select_related("order", "receipt").order_by("date", "id")
    total = ZERO
    for p in qs:
        rows.append([_date(p.date), p.receipt.number if hasattr(p, "receipt") else "", p.order.number, p.order.customer_name, p.get_method_display(), p.amount])
        by[p.get_method_display()] += p.amount
        total += p.amount
    return {"columns": [("Date", "text"), ("Receipt", "text"), ("Order", "text"), ("Customer", "text"), ("Paid by", "text"), ("Amount", "money")],
            "rows": rows, "totals": ["Total", "", "", "", "", total], "bars": list(by.items())}


def r_unpaid(d1, d2):
    groups = {}
    for o in Order.objects.filter(is_void=False).prefetch_related("lines", "payments"):
        if o.balance <= 0:
            continue
        key = (o.customer_id, o.customer_name.strip().lower())
        g = groups.setdefault(key, {"name": o.customer_name, "phone": o.phone, "n": 0, "total": ZERO, "paid": ZERO})
        g["n"] += 1
        g["total"] += o.total
        g["paid"] += o.paid
    items = sorted(groups.values(), key=lambda g: g["total"] - g["paid"], reverse=True)
    rows = [[g["name"], g["phone"], g["n"], g["total"], g["paid"], g["total"] - g["paid"]] for g in items]
    return {"columns": [("Customer", "text"), ("Phone", "text"), ("Orders", "int"), ("Order totals", "money"), ("Paid", "money"), ("Still owed", "money")],
            "rows": rows, "totals": ["Total", "", sum(r[2] for r in rows), sum((r[3] for r in rows), ZERO), sum((r[4] for r in rows), ZERO), sum((r[5] for r in rows), ZERO)],
            "bars": [(r[0], r[5]) for r in rows[:10]], "note": "All dates: this is what is owed today, whatever the date range."}


def r_orders(d1, d2):
    pay = {"paid": "Paid", "part": "Part paid", "none": "Not paid"}
    dl = {"done": "Delivered", "part": "Part delivered", "none": "Not delivered"}
    rows, counts = [], defaultdict(int)
    for o in Order.objects.filter(date__range=(d1, d2)).prefetch_related("lines__delivery_lines__delivery", "payments").order_by("date", "id"):
        if o.is_void:
            status, ps = "Cancelled", ""
        else:
            ps, status = pay[o.pay_status], dl[o.delivery_status]
        counts[status] += 1
        rows.append([_date(o.date), o.number, o.customer_name, o.kind_label, o.blocks_ordered, o.total, o.paid, o.balance if not o.is_void else ZERO, ps, status])
    return {"columns": [("Date", "text"), ("Order", "text"), ("Customer", "text"), ("Type", "text"), ("Blocks", "int"), ("Total", "money"), ("Paid", "money"), ("Owed", "money"), ("Payment", "text"), ("Delivery", "text")],
            "rows": rows, "totals": None, "bars": list(counts.items())}


def r_deliveries(d1, d2):
    rows, by = [], defaultdict(int)
    for x in Delivery.objects.filter(date__range=(d1, d2), is_void=False).select_related("order").prefetch_related("lines__order_line__product").order_by("date", "id"):
        for l in x.lines.all():
            rows.append([_date(x.date), x.order.number, x.order.customer_name, x.order.location, l.order_line.product.short_label, l.quantity])
            by[l.order_line.product.short_label] += l.quantity
    return {"columns": [("Date", "text"), ("Order", "text"), ("Customer", "text"), ("Location", "text"), ("Block", "text"), ("Blocks", "int")],
            "rows": rows, "totals": ["Total", "", "", "", "", sum(r[5] for r in rows)], "bars": list(by.items())}


def r_production(d1, d2):
    rows, by = [], defaultdict(int)
    for r in ProductionRecord.objects.filter(date__range=(d1, d2), is_void=False).select_related("machine", "product").order_by("date", "machine__name"):
        y = (Decimal(r.good_blocks) / r.cement_bags).quantize(Q) if r.cement_bags else None
        rows.append([_date(r.date), r.machine.name, r.product.short_label, r.good_blocks, r.rejected_blocks, r.cement_bags, y if y is not None else ""])
        by[r.machine.name] += r.good_blocks
    good, bags = sum(r[3] for r in rows), sum((r[5] for r in rows), ZERO)
    return {"columns": [("Date", "text"), ("Machine", "text"), ("Block", "text"), ("Good", "int"), ("Rejected", "int"), ("Cement bags", "dec"), ("Blocks per bag", "dec")],
            "rows": rows, "totals": ["Total", "", "", good, sum(r[4] for r in rows), bags, (Decimal(good) / bags).quantize(Q) if bags else ""],
            "bars": list(by.items()), "note": "Blocks per bag is the yield: good blocks divided by cement bags used."}


def r_downtime(d1, d2):
    rows, by = [], defaultdict(int)
    for m in MachineDay.objects.filter(date__range=(d1, d2), is_void=False).select_related("machine").order_by("date", "machine__name"):
        rows.append([_date(m.date), m.machine.name, m.get_status_display(), m.get_reason_display(), m.hours_lost if m.hours_lost is not None else ""])
        by[m.get_reason_display()] += 1
    return {"columns": [("Date", "text"), ("Machine", "text"), ("Status", "text"), ("Reason", "text"), ("Hours lost", "dec")],
            "rows": rows, "totals": None, "bars": list(by.items()), "note": "The bars count days a machine did not work or lost time, by reason."}


def r_materials(d1, d2):
    rows = []
    for role, label, used_field in (("cement", "Cement (bags)", "cement_bags"), ("quarry_dust", "Quarry dust (trips)", "dust_trips")):
        bought = _sum(Purchase.objects.filter(date__range=(d1, d2), is_void=False, product__role=role), "quantity")
        paid = _sum(Purchase.objects.filter(date__range=(d1, d2), is_void=False, product__role=role), "total")
        used = _sum(ProductionRecord.objects.filter(date__range=(d1, d2), is_void=False), used_field)
        rows.append([label, bought, used, bought - used, paid])
    return {"columns": [("Material", "text"), ("Bought", "dec"), ("Used in production", "dec"), ("Bought minus used", "dec"), ("Paid", "money")],
            "rows": rows, "totals": None, "bars": [(r[0], r[1]) for r in rows if r[1]],
            "note": "A positive difference is stock still in the yard or unrecorded use. A negative one means more was used than bought in this period."}


def r_expenses(d1, d2):
    rows, by = [], defaultdict(lambda: ZERO)
    for e in Expense.objects.filter(date__range=(d1, d2), is_void=False).select_related("category").order_by("date", "id"):
        rows.append([_date(e.date), e.category.name, e.description, e.paid_by, e.amount])
        by[e.category.name] += e.amount
    return {"columns": [("Date", "text"), ("Category", "text"), ("What for", "text"), ("Paid by", "text"), ("Amount", "money")],
            "rows": rows, "totals": ["Total", "", "", "", sum((r[4] for r in rows), ZERO)], "bars": list(by.items())}


def r_stock(d1, d2):
    from apps.masters.models import Product
    rows = []
    for p in Product.objects.filter(is_active=True, track_stock=True).order_by("kind", "name"):
        mv = StockMovement.objects.filter(product=p)
        opening = _sum(mv.filter(date__lt=d1), "quantity")
        inn = _sum(mv.filter(date__range=(d1, d2), quantity__gt=0), "quantity")
        out = -_sum(mv.filter(date__range=(d1, d2), quantity__lt=0), "quantity")
        rows.append([p.short_label if p.kind == "finished" else p.name, opening, inn, out, opening + inn - out])
    return {"columns": [("Product", "text"), ("At the start", "dec"), ("Added", "dec"), ("Taken out", "dec"), ("At the end", "dec")],
            "rows": rows, "totals": None, "bars": [(r[0], r[4]) for r in rows if r[4] > 0],
            "note": "Added and taken out include production, deliveries, purchases, corrections and undo entries, all from the stock ledger."}


def r_labour(d1, d2):
    rows = []
    for d, v in by_day(d1, d2).items():
        if v["good"] or v["out"]:
            rows.append([_date(d), v["good"], v["prod_pay"], v["out"], v["payout"], v["labour"]])
    t = lambda i: sum((r[i] for r in rows), ZERO)
    note = "" if pay_rule_is_set() else "The production pay rule is not set yet, so production pay shows 0.00. The admin sets it in Settings."
    return {"columns": [("Date", "text"), ("Blocks made", "int"), ("Production pay", "money"), ("Blocks loaded out", "int"), ("Delivery payout", "money"), ("Labour pay", "money")],
            "rows": rows, "totals": ["Total", int(t(1)), t(2), int(t(3)), t(4), t(5)], "bars": [(r[0], r[5]) for r in rows[-12:]], "note": note}


def r_money(d1, d2):
    rows = []
    for d, v in by_day(d1, d2).items():
        rows.append([_date(d), v["received"], v["expenses"], v["bought"], v["labour"], v["net"]])
    t = lambda i: sum((r[i] for r in rows), ZERO)
    return {"columns": [("Date", "text"), ("Money in", "money"), ("Expenses", "money"), ("Materials bought", "money"), ("Labour pay", "money"), ("Net", "money")],
            "rows": rows, "totals": ["Total", t(1), t(2), t(3), t(4), t(5)], "bars": [(r[0], r[5]) for r in rows[-12:] if r[5] > 0],
            "note": "Net = money in minus expenses, materials bought and labour pay. Money in counts payments on the day they were received, not when the order was made."}


# key: (title, description, function, needs_costs)
REPORTS = {
    "sales": ("Sales and receipts", "Every payment received, with its receipt number.", r_sales, False),
    "unpaid": ("Unpaid balances", "Who still owes money, biggest first.", r_unpaid, False),
    "orders": ("Orders and sales", "Each order with what was paid and delivered.", r_orders, False),
    "deliveries": ("Deliveries", "Blocks that left the yard, by order and block type.", r_deliveries, False),
    "production": ("Production", "Blocks made per machine, block and day, with yield.", r_production, False),
    "downtime": ("Machine downtime", "Days a machine did not work, and why.", r_downtime, False),
    "stock": ("Stock movement", "Start, added, taken out and end for each item.", r_stock, False),
    "materials": ("Cement and dust: bought and used", "Raw materials bought against what production used.", r_materials, True),
    "expenses": ("Expenses", "Spending by category and day.", r_expenses, True),
    "labour": ("Labour pay", "Production pay and delivery payout per day.", r_labour, True),
    "money": ("Money by day", "Money in, money out and net for each day.", r_money, True),
}
