from django.db import migrations


def backfill(apps, schema_editor):
    """Purchases recorded before the ledger existed (Sprint 3) put their stock into it now."""
    Purchase = apps.get_model("procurement", "Purchase")
    StockMovement = apps.get_model("stock", "StockMovement")
    for p in Purchase.objects.filter(is_void=False):
        if not StockMovement.objects.filter(source_type="purchase", source_id=p.pk).exists():
            StockMovement.objects.create(
                product_id=p.product_id, date=p.date, quantity=p.quantity, kind="purchase", source_type="purchase",
                source_id=p.pk, reason="Added from an earlier purchase", created_by_id=p.created_by_id)


class Migration(migrations.Migration):
    dependencies = [("stock", "0001_initial"), ("procurement", "0001_initial")]
    operations = [migrations.RunPython(backfill, migrations.RunPython.noop)]
