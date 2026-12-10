import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def backfill(apps, schema_editor):
    """Payments recorded before receipts existed get one each, in the order the payments were made."""
    Payment, Receipt = apps.get_model("orders", "Payment"), apps.get_model("receipts", "Receipt")
    SiteSetting = apps.get_model("core", "SiteSetting")
    row = SiteSetting.objects.filter(key="receipt_prefix").first()
    prefix = (row.value if row and row.value.strip() else "RC").strip()
    for p in Payment.objects.filter(receipt__isnull=True).order_by("id"):
        r = Receipt.objects.create(payment=p, number=f"{prefix}-tmp-{p.pk}")
        r.number = f"{prefix}-{r.pk:05d}"
        r.save(update_fields=["number"])


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("orders", "0002_order_kind"),
        ("core", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(name="Receipt", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("number", models.CharField(max_length=30, unique=True)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("payment", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="receipt", to="orders.payment")),
        ], options={"ordering": ["-id"]}),
        migrations.CreateModel(name="PrintLog", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("kind", models.CharField(choices=[("receipt", "Receipt"), ("delivery_note", "Delivery note")], max_length=14)),
            ("object_id", models.PositiveIntegerField()),
            ("copy_no", models.PositiveIntegerField(help_text="1 is the original, 2 and up are duplicates.")),
            ("printed_at", models.DateTimeField(auto_now_add=True)),
            ("printed_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to=settings.AUTH_USER_MODEL)),
        ], options={"ordering": ["-id"]}),
        migrations.AddIndex(model_name="printlog", index=models.Index(fields=["kind", "object_id"], name="receipts_pr_kind_eafac0_idx")),
        migrations.AddConstraint(model_name="printlog", constraint=models.UniqueConstraint(fields=("kind", "object_id", "copy_no"), name="one_print_per_copy")),
        migrations.RunPython(backfill, migrations.RunPython.noop),
    ]
