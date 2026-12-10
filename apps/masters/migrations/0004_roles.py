from django.db import migrations


def set_roles(apps, schema_editor):
    Product = apps.get_model("masters", "Product")
    for name, role in (("Cement", "cement"), ("Quarry dust", "quarry_dust")):
        Product.objects.filter(name=name, kind="raw", role="").update(role=role)


class Migration(migrations.Migration):
    dependencies = [("masters", "0003_product_role_product_unique_product_role")]
    operations = [migrations.RunPython(set_roles, migrations.RunPython.noop)]
