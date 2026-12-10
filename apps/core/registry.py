"""What can be configured: business settings and plugins. Add new ones here."""

# type: str | int | decimal. Only the admin can change any setting (the delivery payout rate included).
SETTINGS = [
    {"key": "company_name", "label": "Company name", "type": "str", "default": "Mont Richcon Block Factory"},
    {"key": "currency", "label": "Currency symbol", "type": "str", "default": "GH₵"},
    {"key": "curing_days", "label": "Curing days before blocks can be sold or delivered", "type": "int", "default": "2"},
    {"key": "delivery_payout_rate", "label": "Delivery payout per block loaded (paid to the loader team)", "type": "decimal", "default": "0.40"},
    {"key": "production_pay_per_block", "label": "Production pay per good block (0 until the rule is decided)", "type": "decimal", "default": "0.00"},
    {"key": "production_pay_per_bag", "label": "Production pay per cement bag used (0 until the rule is decided)", "type": "decimal", "default": "0.00"},
    {"key": "receipt_prefix", "label": "Receipt number prefix", "type": "str", "default": "RC"},
]
SETTINGS_BY_KEY = {s["key"]: s for s in SETTINGS}

# Plugins stay hidden and blocked until the admin switches them on. soon=True: wanted first.
FEATURES = [
    {"key": "notifications", "name": "SMS / WhatsApp notifications", "soon": True,
     "description": "Messages to customers when an order is confirmed, dispatched and delivered."},
    {"key": "spreadsheet_import", "name": "Spreadsheet import", "soon": True,
     "description": "Reads the old workbook (many sheets) sheet by sheet, with a preview before saving."},
    {"key": "payroll", "name": "Payroll and casual labour", "soon": True,
     "description": "Workers, wages, advances and pay history."},
    {"key": "quotes_invoices", "name": "Quotes and invoices", "soon": True,
     "description": "Quote, then order, then invoice, with printable PDFs."},
    {"key": "customer_ledger", "name": "Customer ledger", "soon": False,
     "description": "Statements and ageing of unpaid balances."},
    {"key": "proof_of_delivery", "name": "Proof of delivery", "soon": False,
     "description": "Photo and signature at delivery."},
    {"key": "tracking_link", "name": "Customer tracking link", "soon": False,
     "description": "Customers open a link to see order and delivery status."},
    {"key": "fleet", "name": "Vehicles and drivers", "soon": False,
     "description": "Trip costs, fuel and maintenance."},
    {"key": "supplier_payables", "name": "Supplier payables", "soon": False,
     "description": "What is owed to suppliers and payment history."},
    {"key": "price_lists", "name": "Price lists and discounts", "soon": False,
     "description": "Different prices per customer or quantity."},
    {"key": "multi_site", "name": "Multi-site", "soon": False,
     "description": "More than one factory or yard."},
]
FEATURES_BY_KEY = {f["key"]: f for f in FEATURES}

# Build progress shown to the admin on the home page. state: done | now | todo
BUILD_STEPS = [
    ("Users, permissions, audit", "done"),
    ("Products, machines, customers, suppliers, vehicles, categories", "done"),
    ("Procurement and expenses", "done"),
    ("Production, downtime, stock ledger", "done"),
    ("Orders, payments, deliveries", "done"),
    ("Receipts", "done"),
    ("Daily summary, labour pay, reports", "done"),
    ("Plugin work: import, notifications, payroll, quotes", "todo"),
    ("Public website and WhatsApp button", "todo"),
    ("Polish, backups, hosting", "todo"),
]
