from django.urls import reverse

from apps.accounts.services import has_perm_code

from .registry import MASTERS

# Screens that are not simple lists: (group, title, url name, permission, icon, url-name prefix for "you are here")
MODULES = [
    ("Sales", "Orders and sales", "order_list", "orders.view", "journal", "order_"),
    ("Sales", "Deliveries", "delivery_list", "deliveries.view", "truck", "delivery_"),
    ("Sales", "Receipts", "receipt_list", "receipts.view", "journal", "receipt_"),
    ("Operations", "Production", "production_list", "production.view", "layers", "production_"),
    ("Inventory", "Stock", "stock_overview", "stock.view", "stack", "stock_"),
    ("Inventory", "Procurement", "purchase_list", "procurement.view", "cart", "purchase_"),
    ("Money", "Expenses", "expense_list", "expenses.view", "wallet", "expense_"),
    ("Reports", "Daily summary", "daily_summary", "reports.view", "chart", "daily_"),
    ("Reports", "Reports", "report_list", "reports.view", "journal", "report_"),
]


def nav(request):
    """The screens this user may open, grouped for the sidebar. Each item: title, url, icon, current."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    match = getattr(request, "resolver_match", None)
    url_name = match.url_name if match else ""
    key = match.kwargs.get("key", "") if match else ""
    groups = {}
    for group, title, name, perm, icon, prefix in MODULES:
        if has_perm_code(user, perm):
            groups.setdefault(group, []).append(
                {"title": title, "url": reverse(name), "icon": icon, "current": (url_name or "").startswith(prefix)})
    for m in MASTERS:
        if m.in_menu and has_perm_code(user, m.view):
            groups.setdefault(m.group, []).append(
                {"title": m.title, "url": reverse("master_list", args=[m.key]), "icon": m.icon, "current": key == m.key})
    order = ["Sales", "Operations", "Inventory", "Money", "Reports", "Lists", "Factory"]
    return {"nav_groups": [(g, groups[g]) for g in order if g in groups]}
