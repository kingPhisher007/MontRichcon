"""One description per master list. The generic views, URLs and sidebar are all built from this,
so adding a list later means adding one entry here plus its model and form."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Master:
    key: str            # url prefix and audit prefix, e.g. "product"
    plural: str         # "products"
    title: str          # "Products"
    singular: str       # "product"
    icon: str
    model: str          # model class name in models.py
    view: str           # permission codes
    add: str
    edit: str
    deactivate: str
    columns: list = field(default_factory=list)   # [(label, attribute path)]
    group: str = "Lists"
    blurb: str = ""
    in_menu: bool = True   # False: still reachable by address, but not shown in the sidebar


MASTERS = [
    Master("product", "products", "Products", "product", "box", "Block",
           "products.view", "products.add", "products.edit", "products.delete",
           [("Product", "name"), ("Price", "price_text"), ("Low stock", "low_stock_text")],
           blurb="The blocks you sell, with their selling prices. Cement and quarry dust are under Raw materials."),
    Master("material", "raw materials", "Raw materials", "raw material", "layers", "RawMaterial",
           "products.view", "products.add", "products.edit", "products.delete",
           [("Material", "name"), ("Brand", "brand"), ("Grade", "grade"), ("Counted in", "unit"), ("Low stock", "low_stock_text")],
           group="Inventory",
           blurb="What you buy to make blocks. Cement is tracked in bags; for quarry dust only what you buy is counted."),
    Master("customer", "customers", "Customers", "customer", "user", "Customer",
           "customers.view", "customers.add", "customers.edit", "customers.delete",
           [("Customer", "name"), ("Phone", "phone"), ("Address", "address")],
           blurb="People and firms you sell to, with their delivery sites."),
    Master("supplier", "suppliers", "Suppliers", "supplier", "store", "Supplier",
           "suppliers.view", "suppliers.add", "suppliers.edit", "suppliers.delete",
           [("Supplier", "name"), ("Phone", "phone"), ("Supplies", "supplies")],
           blurb="Who you buy cement and quarry dust from."),
    Master("machine", "machines", "Machines", "machine", "cog", "Machine",
           "production.view", "production.manage_machines", "production.manage_machines", "production.manage_machines",
           [("Machine", "name")], group="Factory", in_menu=False,
           blurb="The block-making machines. Retire one instead of deleting it."),
    Master("vehicle", "vehicles", "Vehicles", "vehicle", "truck", "Vehicle",
           "vehicles.view", "vehicles.add", "vehicles.edit", "vehicles.delete",
           [("Vehicle", "name"), ("Plate", "plate"), ("Notes", "notes")], group="Factory", in_menu=False,
           blurb="Your own trucks, used on deliveries."),
    Master("driver", "drivers", "Drivers", "driver", "steering", "Driver",
           "vehicles.view", "vehicles.add", "vehicles.edit", "vehicles.delete",
           [("Driver", "name"), ("Phone", "phone"), ("Notes", "notes")], group="Factory", in_menu=False,
           blurb="People who drive. They do not need a login."),
    Master("expense_category", "expense categories", "Expense categories", "expense category", "tag", "ExpenseCategory",
           "expenses.view", "expenses.manage_categories", "expenses.manage_categories", "expenses.manage_categories",
           [("Category", "name")], group="Factory",
           blurb="The headings daily spending is filed under."),
]
BY_KEY = {m.key: m for m in MASTERS}
