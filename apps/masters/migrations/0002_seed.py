from django.db import migrations

BLOCKS = [(4, "solid"), (5, "hollow"), (5, "solid"), (6, "hollow"), (6, "solid")]
CATEGORIES = ["Tools", "Safety gear", "Electricity (prepaid)", "Fuel", "Repairs", "Transport", "Casual labour", "Miscellaneous"]


def seed(apps, schema_editor):
    Product = apps.get_model("masters", "Product")
    Machine = apps.get_model("masters", "Machine")
    ExpenseCategory = apps.get_model("masters", "ExpenseCategory")
    # Selling prices are left empty on purpose: the owner enters the real ones.
    for size, kind in BLOCKS:
        Product.objects.get_or_create(
            name=f'{kind.capitalize()} {size}"',
            defaults=dict(kind="finished", size_inches=size, block_type=kind, unit="block"),
        )
    Product.objects.get_or_create(name="Cement", defaults=dict(kind="raw", unit="bag"))
    Product.objects.get_or_create(name="Quarry dust", defaults=dict(kind="raw", unit="trip"))
    for n in (1, 2, 3):
        Machine.objects.get_or_create(name=f"Machine {n}")
    for name in CATEGORIES:
        ExpenseCategory.objects.get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("masters", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
