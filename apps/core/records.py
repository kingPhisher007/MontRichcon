"""Shared rules for money records: who may see them, voiding, CSV export, and chart geometry."""
import csv
from datetime import date, timedelta

from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.utils import timezone

from apps.accounts.services import has_perm_code, require_perm
from apps.audit import service as audit


def visible_to(qs, user):
    """Without `records.view_all` a user sees only the records they created."""
    if has_perm_code(user, "records.view_all"):
        return qs
    return qs.filter(created_by=user)


class VoidError(ValueError):
    pass


def void(actor, obj, reason, perm, action, request=None):
    require_perm(actor, perm)
    reason = (reason or "").strip()
    if obj.is_void:
        raise VoidError("This record is already void.")
    if len(reason) < 3:
        raise VoidError("Give a reason for voiding it (at least a few words).")
    obj.is_void, obj.void_reason, obj.voided_by, obj.voided_at = True, reason[:200], actor, timezone.now()
    obj.save(update_fields=["is_void", "void_reason", "voided_by", "voided_at"])
    audit.log(actor, action, target=obj, detail={"reason": obj.void_reason}, request=request)


def _safe(value):
    """Stop spreadsheet formula injection: a cell starting with = + - @ is read as a formula."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


def csv_response(filename, header, rows):
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(resp)
    writer.writerow(header)
    for row in rows:
        writer.writerow([_safe(c) for c in row])
    return resp


def parse_date(raw, default):
    try:
        return date.fromisoformat(raw)
    except (TypeError, ValueError):
        return default


def month_range(today=None):
    today = today or timezone.localdate()
    return today.replace(day=1), today


def default_range(today=None):
    """Last 30 days including today. A calendar month would be nearly empty on the 1st."""
    today = today or timezone.localdate()
    return today - timedelta(days=29), today


def week_start(d):
    return d - timedelta(days=d.weekday())


def bar_geometry(items, width=560, chart_h=100, base=118):
    """items: [(label, value, tooltip)] -> bars for an SVG of height 150. Zero bars get a thin stub."""
    top = max((float(v) for _, v, _ in items), default=0) or 1
    slot = width / max(len(items), 1)
    bars = []
    for i, (label, value, tip) in enumerate(items):
        h = max(3, round(chart_h * float(value) / top)) if value else 3
        bars.append({"x": round(i * slot + 8, 1), "w": round(slot - 16, 1), "y": base - h, "h": h, "zero": not value,
                     "cx": round(i * slot + slot / 2, 1), "label": label, "tip": tip})
    return bars, top


def sparkline(values, width=180, height=44, pad=5):
    """values (oldest first) -> polyline points and dot coordinates; None if fewer than 2 values."""
    vals = [float(v) for v in values]
    if len(vals) < 2:
        return None
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1
    step = (width - 2 * pad) / (len(vals) - 1)
    pts = [(round(pad + i * step, 1), round(pad + (height - 2 * pad) * (1 - (v - lo) / span), 1)) for i, v in enumerate(vals)]
    return {"points": " ".join(f"{x},{y}" for x, y in pts), "last": pts[-1], "w": width, "h": height}


def hbars(rows):
    """[(label, value)] -> [{label, value, pct}] largest first; bars are scaled from zero."""
    rows = sorted(((l, v) for l, v in rows if v), key=lambda r: r[1], reverse=True)
    top = rows[0][1] if rows else 0
    return [{"label": l, "value": v, "pct": round(float(v / top) * 100) if top else 0} for l, v in rows]
