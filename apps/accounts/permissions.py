"""The permission catalogue: every action a user can be allowed to do.

Permissions are plain codes like "orders.add". The admin (superuser) can do everything.
Everyone else can do only what the admin has granted.

admin_only  -> can never be granted to anyone but an admin (settings, users, rates).
limitable   -> may be granted with a use count that counts down to zero (receipts, per dr_doak).
              Every other permission is permanent until the admin revokes it.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Perm:
    code: str
    label: str
    module: str
    admin_only: bool = False
    limitable: bool = False


MODULES = [
    ("customers", "Customers"),
    ("products", "Products"),
    ("suppliers", "Suppliers"),
    ("vehicles", "Vehicles and drivers"),
    ("procurement", "Procurement (cement, quarry dust)"),
    ("expenses", "Daily expenditure"),
    ("production", "Production"),
    ("orders", "Orders"),
    ("deliveries", "Deliveries"),
    ("payments", "Payments"),
    ("receipts", "Receipts"),
    ("stock", "Stock"),
    ("reports", "Reports"),
    ("records", "Record visibility"),
    ("audit", "Audit log"),
    ("users", "Users and permissions"),
    ("settings", "Settings and plugins"),
]


def _p(module, action, label, **kw):
    return Perm(f"{module}.{action}", label, module, **kw)


CATALOG = [
    _p("customers", "view", "View customers"),
    _p("customers", "add", "Add customers"),
    _p("customers", "edit", "Edit customers"),
    _p("customers", "delete", "Deactivate and reactivate customers"),
    _p("products", "view", "View products"),
    _p("products", "add", "Add products"),
    _p("products", "edit", "Edit products"),
    _p("products", "delete", "Deactivate and reactivate products"),
    _p("products", "change_price", "Change selling prices"),
    _p("suppliers", "view", "View suppliers"),
    _p("suppliers", "add", "Add suppliers"),
    _p("suppliers", "edit", "Edit suppliers"),
    _p("suppliers", "delete", "Deactivate and reactivate suppliers"),
    _p("vehicles", "view", "View vehicles and drivers"),
    _p("vehicles", "add", "Add vehicles and drivers"),
    _p("vehicles", "edit", "Edit vehicles and drivers"),
    _p("vehicles", "delete", "Deactivate and reactivate vehicles and drivers"),
    _p("procurement", "view", "View purchases"),
    _p("procurement", "add", "Record purchases"),
    _p("procurement", "edit", "Edit purchases"),
    _p("procurement", "delete", "Void purchases (with a reason)"),
    _p("procurement", "export", "Export purchases"),
    _p("expenses", "view", "View expenses"),
    _p("expenses", "add", "Record expenses"),
    _p("expenses", "edit", "Edit expenses"),
    _p("expenses", "delete", "Void expenses (with a reason)"),
    _p("expenses", "export", "Export expenses"),
    _p("expenses", "manage_categories", "Add, rename and retire expense categories"),
    _p("production", "view", "View production"),
    _p("production", "add", "Record production"),
    _p("production", "edit", "Edit production"),
    _p("production", "delete", "Void production and downtime records (with a reason)"),
    _p("production", "manage_machines", "Add, rename and retire machines"),
    _p("orders", "view", "View orders"),
    _p("orders", "add", "Create orders"),
    _p("orders", "edit", "Edit orders"),
    _p("orders", "cancel", "Cancel orders and void their payments"),
    _p("orders", "change_price", "Change the price on an order line (for example far deliveries)"),
    _p("orders", "approve_credit", "Approve a credit sale (deliver before full payment)"),
    _p("orders", "export", "Export orders"),
    _p("deliveries", "view", "View deliveries"),
    _p("deliveries", "add", "Schedule and load deliveries"),
    _p("deliveries", "edit", "Edit deliveries"),
    _p("deliveries", "complete", "Mark a delivery completed"),
    _p("deliveries", "print", "Print delivery notes"),
    _p("payments", "view", "View payments"),
    _p("payments", "add", "Record payments"),
    _p("receipts", "view", "View receipts"),
    _p("receipts", "issue", "Issue receipts", limitable=True),
    _p("receipts", "reprint", "Reprint receipts", limitable=True),
    _p("receipts", "void", "Void receipts"),
    _p("stock", "view", "View stock"),
    _p("stock", "adjust", "Adjust stock manually"),
    _p("reports", "view", "View reports"),
    _p("reports", "export", "Export reports (Excel, PDF)"),
    _p("reports", "view_costs", "See costs, pay and profit"),
    _p("records", "view_all", "See every user's records, not only their own"),
    _p("audit", "view", "View the audit log"),
    _p("users", "manage", "Create users and set their permissions", admin_only=True),
    _p("settings", "manage", "Change settings, rates (including the delivery payout rate) and plugins", admin_only=True),
]

BY_CODE = {p.code: p for p in CATALOG}
GRANTABLE = [p for p in CATALOG if not p.admin_only]


def grouped_grantable():
    """[(module_label, [Perm, ...]), ...] for the permission screen."""
    out = []
    for key, label in MODULES:
        perms = [p for p in GRANTABLE if p.module == key]
        if perms:
            out.append((label, perms))
    return out


# Starting points only. The admin can add or remove anything per person afterwards.
ROLE_TEMPLATES = {
    "manager": {
        "label": "Manager",
        "codes": [p.code for p in GRANTABLE if p.code not in ("receipts.void", "stock.adjust")],
    },
    "sales_clerk": {
        "label": "Sales clerk",
        "codes": [
            "customers.view", "customers.add", "customers.edit", "products.view",
            "orders.view", "orders.add", "orders.edit", "payments.view", "payments.add",
            "receipts.view", "receipts.issue", "deliveries.view", "stock.view",
        ],
    },
    "production_supervisor": {
        "label": "Production supervisor",
        "codes": [
            "production.view", "production.add", "production.edit", "stock.view",
            "products.view", "procurement.view", "reports.view",
        ],
    },
    "store_keeper": {
        "label": "Store keeper",
        "codes": [
            "procurement.view", "procurement.add", "procurement.edit", "suppliers.view", "suppliers.add",
            "expenses.view", "expenses.add", "stock.view", "products.view",
        ],
    },
    "driver": {
        "label": "Driver",
        "codes": ["deliveries.view", "deliveries.complete", "orders.view"],
    },
}
