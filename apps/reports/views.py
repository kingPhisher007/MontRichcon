from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone

from apps.accounts.decorators import permission_required
from apps.accounts.services import has_perm_code
from apps.audit import service as audit
from apps.core import records

from . import services

KIND_CLASS = {"money": "money", "int": "num", "dec": "num"}


def _fmt(value, kind):
    if value == "" or value is None:
        return ""
    if kind == "money":
        return f"{Decimal(value):,.2f}"
    if kind == "dec":
        return f"{Decimal(value).normalize():,f}" if Decimal(value) == Decimal(value).to_integral() else f"{Decimal(value):,.2f}"
    if kind == "int":
        return f"{int(value):,}"
    return str(value)


@permission_required("reports.view")
def daily_summary(request):
    today = timezone.localdate()
    d = min(records.parse_date(request.GET.get("date"), today), today)
    costs = has_perm_code(request.user, "reports.view_costs")
    s = services.daily(d)
    s["costs"] = costs
    ctx = {"s": s, "d": d, "prev": d - timedelta(days=1), "next": d + timedelta(days=1) if d < today else None, "today": today,
           "methods": records.hbars([(k, v) for k, v in s["by_method"].items()]),
           "cats": records.hbars(s["by_category"].items()) if costs else [], "costs": costs,
           "rule_set": services.pay_rule_is_set()}
    return render(request, "reports/daily.html", ctx)


@permission_required("reports.view")
def report_list(request):
    costs = has_perm_code(request.user, "reports.view_costs")
    items = [{"key": k, "title": t, "desc": desc} for k, (t, desc, _, needs) in services.REPORTS.items() if costs or not needs]
    return render(request, "reports/list.html", {"items": items})


@permission_required("reports.view")
def report_view(request, key):
    spec = services.REPORTS.get(key)
    if spec is None:
        raise Http404
    title, desc, fn, needs_costs = spec
    if needs_costs and not has_perm_code(request.user, "reports.view_costs"):
        raise PermissionDenied
    today = timezone.localdate()
    first, _ = records.default_range()
    d1 = records.parse_date(request.GET.get("from"), first)
    d2 = records.parse_date(request.GET.get("to"), today)
    if d1 > d2:
        d1, d2 = d2, d1
    data = fn(d1, d2)
    if request.GET.get("export") == "csv":
        if not has_perm_code(request.user, "reports.export"):
            raise PermissionDenied
        audit.log(request.user, "report.exported", detail={"report": key, "from": str(d1), "to": str(d2)}, request=request)
        rows = list(data["rows"]) + ([data["totals"]] if data.get("totals") else [])
        return records.csv_response(f"{key}_{d1}_{d2}.csv", [c[0] for c in data["columns"]], rows)
    kinds = [c[1] for c in data["columns"]]
    rows = [[{"v": _fmt(v, k), "cls": KIND_CLASS.get(k, "")} for v, k in zip(r, kinds)] for r in data["rows"]]
    totals = [{"v": _fmt(v, k), "cls": KIND_CLASS.get(k, "")} for v, k in zip(data["totals"], kinds)] if data.get("totals") else None
    ctx = {"key": key, "title": title, "desc": desc, "date_from": d1, "date_to": d2, "columns": [c[0] for c in data["columns"]],
           "kinds": kinds, "rows": rows, "totals": totals, "bars": records.hbars([(l, Decimal(v)) for l, v in data.get("bars", [])]),
           "note": data.get("note", ""), "can_export": has_perm_code(request.user, "reports.export"),
           "ranged": key != "unpaid"}
    return render(request, "reports/report.html", ctx)
