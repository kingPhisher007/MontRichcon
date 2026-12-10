from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts import services as acc
from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.masters.models import Machine, Product, Supplier
from apps.procurement.models import Purchase

from . import services
from .models import LedgerError, StockMovement


class Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password="Boss-pass-123")
        self.staff = User.objects.create_user("amma", password="Amma-pass-123")
        self.cement = Product.objects.get(role="cement")
        self.dust = Product.objects.get(role="quarry_dust")
        self.block = Product.objects.get(name='Solid 5"')
        self.today = timezone.localdate()

    def give(self, *codes):
        for c in codes:
            acc.grant(self.admin, self.staff, c)
        self.staff = User.objects.get(pk=self.staff.pk)

    def level(self, product):
        return [r for r in services.levels() if r["product"].pk == product.pk][0]


class RolesTests(Base):
    def test_cement_and_dust_roles_are_seeded_and_survive_renaming(self):
        self.cement.name = "OPC cement 42.5"
        self.cement.save()
        self.assertEqual(services.raw_product("cement").pk, self.cement.pk)

    def test_role_is_not_editable_in_the_product_form(self):
        from apps.masters.forms import ProductForm
        self.assertNotIn("role", ProductForm().fields)


class LedgerImmutabilityTests(Base):
    def test_rows_cannot_be_changed_or_deleted(self):
        m = services.post(self.admin, self.cement, 10, "purchase", self.today)
        m.quantity = 99
        with self.assertRaises(LedgerError):
            m.save()
        with self.assertRaises(LedgerError):
            m.delete()
        with self.assertRaises(LedgerError):
            StockMovement.objects.all().update(quantity=0)
        with self.assertRaises(LedgerError):
            StockMovement.objects.all().delete()

    def test_zero_movements_are_skipped(self):
        self.assertIsNone(services.post(self.admin, self.cement, 0, "purchase", self.today))
        self.assertEqual(StockMovement.objects.count(), 0)


class LevelsTests(Base):
    def test_on_hand_is_the_sum_of_the_ledger(self):
        services.post(self.admin, self.cement, 100, "purchase", self.today)
        services.post(self.admin, self.cement, -30, "usage", self.today)
        self.assertEqual(self.level(self.cement)["on_hand"], Decimal("70"))

    def test_curing_blocks_are_counted_but_not_available(self):
        services.post(self.admin, self.block, 500, "production", self.today, available_on=self.today + timedelta(days=2))
        services.post(self.admin, self.block, 200, "opening", self.today - timedelta(days=9))
        r = self.level(self.block)
        self.assertEqual((r["on_hand"], r["curing"], r["available"]), (700, 500, 200))
        self.assertEqual(r["next_ready"], self.today + timedelta(days=2))

    def test_blocks_become_available_when_curing_ends(self):
        services.post(self.admin, self.block, 500, "production", self.today - timedelta(days=3), available_on=self.today - timedelta(days=1))
        r = self.level(self.block)
        self.assertEqual((r["curing"], r["available"]), (0, 500))

    def test_low_stock_flag_uses_available_not_on_hand(self):
        self.block.low_stock_level = 300
        self.block.save()
        services.post(self.admin, self.block, 1000, "production", self.today, available_on=self.today + timedelta(days=2))
        self.assertTrue(self.level(self.block)["low"])
        services.post(self.admin, self.block, 400, "opening", self.today)
        self.assertFalse(self.level(self.block)["low"])

    def test_negative_stock_is_flagged_not_blocked(self):
        services.post(self.admin, self.cement, -5, "usage", self.today)
        r = self.level(self.cement)
        self.assertTrue(r["negative"])
        self.assertEqual(services.negative_products([self.cement]), ["Cement"])

    def test_inactive_product_with_no_stock_is_hidden(self):
        self.dust.is_active = False
        self.dust.save()
        self.assertNotIn(self.dust.pk, [r["product"].pk for r in services.levels()])

    def test_reversal_cancels_the_original_including_curing(self):
        class Src:
            pk = 7
            class _meta:
                model_name = "productionrecord"
        services.post(self.admin, self.block, 100, "production", self.today, source=Src, available_on=self.today + timedelta(days=2))
        services.reverse_source(self.admin, Src)
        r = self.level(self.block)
        self.assertEqual((r["on_hand"], r["curing"], r["available"]), (0, 0, 0))
        services.reverse_source(self.admin, Src)  # a second reverse does nothing
        self.assertEqual(StockMovement.objects.count(), 2)


class AdjustTests(Base):
    def test_needs_permission(self):
        with self.assertRaises(Exception):
            services.adjust(self.staff, self.cement, 10, "opening", "counted on site")

    def test_opening_balance_and_correction_are_audited(self):
        services.adjust(self.admin, self.cement, 250, "opening", "counted on site")
        services.adjust(self.admin, self.cement, -12, "adjustment", "damaged by rain")
        self.assertEqual(self.level(self.cement)["on_hand"], Decimal("238"))
        self.assertTrue(AuditLog.objects.filter(action="stock.opening").exists())
        self.assertEqual(AuditLog.objects.get(action="stock.adjustment").detail["reason"], "damaged by rain")

    def test_rules(self):
        for args in ((self.cement, 5, "opening", ""), (self.cement, 0, "adjustment", "no change"), (self.cement, -5, "opening", "bad sign"),
                     (self.cement, 5, "purchase", "wrong kind"), (self.cement, 5, "opening", "future", self.today + timedelta(days=1))):
            with self.assertRaises(services.StockError):
                services.adjust(self.admin, *args)
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_opening_blocks_are_available_immediately(self):
        services.adjust(self.admin, self.block, 400, "opening", "counted on site")
        self.assertEqual(self.level(self.block)["available"], 400)


class PurchaseLinkTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)
        self.sup = Supplier.objects.create(name="Depot")

    def form(self, **kw):
        d = {"date": self.today.isoformat(), "supplier": self.sup.pk, "product": self.cement.pk, "quantity": "100", "unit_price": "80",
             "received_by": "Yaw", "payment_method": "cash", "reference": "", "notes": ""}
        d.update(kw)
        return d

    def test_purchase_adds_raw_stock(self):
        self.client.post(reverse("purchase_add"), self.form())
        self.assertEqual(self.level(self.cement)["on_hand"], Decimal("100"))

    def test_editing_quantity_replaces_the_movement(self):
        self.client.post(reverse("purchase_add"), self.form())
        p = Purchase.objects.get()
        self.client.post(reverse("purchase_edit", args=[p.pk]), self.form(quantity="60"))
        self.assertEqual(self.level(self.cement)["on_hand"], Decimal("60"))

    def test_editing_notes_leaves_the_ledger_alone(self):
        self.client.post(reverse("purchase_add"), self.form())
        p = Purchase.objects.get()
        n = StockMovement.objects.count()
        self.client.post(reverse("purchase_edit", args=[p.pk]), self.form(notes="paid late"))
        self.assertEqual(StockMovement.objects.count(), n)

    def test_voiding_a_purchase_removes_its_stock(self):
        self.client.post(reverse("purchase_add"), self.form())
        p = Purchase.objects.get()
        self.client.post(reverse("purchase_void", args=[p.pk]), {"reason": "entered twice"})
        self.assertEqual(self.level(self.cement)["on_hand"], Decimal("0"))
        self.assertEqual(StockMovement.objects.filter(kind="reversal").count(), 1)


class ScreenTests(Base):
    def test_blocked_without_permission(self):
        self.client.force_login(self.staff)
        for name in ("stock_overview", "stock_history", "stock_adjust"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)

    def test_view_permission_shows_overview_but_not_adjust(self):
        self.give("stock.view")
        self.client.force_login(self.staff)
        r = self.client.get(reverse("stock_overview"))
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, reverse("stock_adjust"))
        self.assertEqual(self.client.get(reverse("stock_adjust")).status_code, 403)

    def test_adjust_screen_saves_and_rejects_empty_reason(self):
        self.client.force_login(self.admin)
        data = {"product": self.cement.pk, "kind": "opening", "quantity": "300", "date": self.today.isoformat(), "reason": ""}
        self.assertEqual(self.client.post(reverse("stock_adjust"), data).status_code, 200)
        data["reason"] = "counted on site"
        self.assertEqual(self.client.post(reverse("stock_adjust"), data).status_code, 302)
        self.assertEqual(self.level(self.cement)["on_hand"], Decimal("300"))

    def test_history_filters_and_bad_input(self):
        services.adjust(self.admin, self.cement, 10, "opening", "counted")
        services.adjust(self.admin, self.cement, 5, "adjustment", "found more")
        self.client.force_login(self.admin)
        r = self.client.get(reverse("stock_history") + f"?item={self.cement.pk}&kind=adjustment")
        self.assertEqual([m.product for m in r.context["rows"]], [self.cement])
        self.assertEqual(self.client.get(reverse("stock_history") + "?from=x&item=abc&kind=zzz").status_code, 200)

    def test_ledger_has_no_edit_or_delete_url(self):
        from django.urls import get_resolver
        names = {p.name for p in get_resolver().url_patterns[0].url_patterns if hasattr(p, "name")}
        self.assertFalse({n for n in names if n and n.startswith("stock_")} - {"stock_overview", "stock_history", "stock_adjust"})


class DustTests(TestCase):
    def test_dust_purchases_are_counted_for_a_period_but_not_kept_in_stock(self):
        from datetime import timedelta
        from decimal import Decimal
        from django.utils import timezone
        from apps.accounts.models import User
        from apps.masters.models import Supplier
        from apps.procurement.models import Purchase
        admin = User.objects.create_superuser("boss", password="Boss-pass-123")
        dust = Product.objects.get(role="quarry_dust")
        sup = Supplier.objects.create(name="Quarry Co")
        today = timezone.localdate()
        Purchase.objects.create(date=today, supplier=sup, product=dust, quantity=Decimal("3"), unit_price=Decimal("400"), created_by=admin)
        Purchase.objects.create(date=today - timedelta(days=60), supplier=sup, product=dust, quantity=Decimal("2"), unit_price=Decimal("400"), created_by=admin)
        self.client.force_login(admin)
        r = self.client.get(reverse("stock_overview"))
        self.assertEqual(r.context["dust_trips"], 3)
        self.assertEqual(self.client.get(reverse("stock_overview") + "?dust=90").context["dust_trips"], 5)
        self.assertNotIn(dust.pk, [x["product"].pk for x in services.levels()])
        self.assertEqual(services.post(admin, dust, 5, "purchase", today), None)
