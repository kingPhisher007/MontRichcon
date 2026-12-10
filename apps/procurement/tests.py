from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts import services as acc
from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.masters.models import Product, Supplier

from .models import Purchase


class Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password="Boss-pass-123")
        self.staff = User.objects.create_user("amma", password="Amma-pass-123")
        self.other = User.objects.create_user("kojo", password="Kojo-pass-123")
        self.cement = Product.objects.get(name="Cement")
        self.dust = Product.objects.get(name="Quarry dust")
        self.sup = Supplier.objects.create(name="Cement Depot")

    def give(self, user, *codes):
        for c in codes:
            acc.grant(self.admin, user, c)

    def make(self, user=None, **kw):
        data = dict(supplier=self.sup, product=self.cement, quantity=Decimal("100"), unit_price=Decimal("82.50"),
                    received_by="Yaw", created_by=user or self.admin)
        data.update(kw)
        return Purchase.objects.create(**data)

    def form(self, **kw):
        data = {"date": timezone.localdate().isoformat(), "supplier": self.sup.pk, "product": self.cement.pk, "quantity": "50",
                "unit_price": "80", "received_by": "Yaw", "payment_method": "cash", "reference": "WB-1", "notes": ""}
        data.update(kw)
        return data


class ModelTests(Base):
    def test_total_is_quantity_times_price(self):
        self.assertEqual(self.make(quantity=Decimal("2.5"), unit_price=Decimal("300")).total, Decimal("750.00"))

    def test_total_recomputed_on_change(self):
        p = self.make()
        p.unit_price = Decimal("90")
        p.save()
        self.assertEqual(p.total, Decimal("9000.00"))


class FormRuleTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def post(self, **kw):
        return self.client.post(reverse("purchase_add"), self.form(**kw))

    def test_records_a_purchase_and_audits_it(self):
        r = self.post()
        self.assertEqual(r.status_code, 302)
        p = Purchase.objects.get()
        self.assertEqual((p.total, p.created_by), (Decimal("4000.00"), self.admin))
        self.assertTrue(AuditLog.objects.filter(action="purchase.created", target_id=str(p.pk)).exists())

    def test_finished_blocks_cannot_be_bought_here(self):
        block = Product.objects.filter(kind="finished").first()
        r = self.post(product=block.pk)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Purchase.objects.exists())

    def test_inactive_supplier_not_offered(self):
        self.sup.is_active = False
        self.sup.save()
        self.assertEqual(self.post().status_code, 200)

    def test_future_date_rejected(self):
        r = self.post(date=(timezone.localdate() + timedelta(days=1)).isoformat())
        self.assertContains(r, "cannot be in the future")

    def test_zero_or_negative_numbers_rejected(self):
        self.assertContains(self.post(quantity="0"), "more than zero")
        self.assertContains(self.post(unit_price="-5"), "more than zero")
        self.assertFalse(Purchase.objects.exists())

    def test_part_trips_allowed_for_quarry_dust(self):
        self.assertEqual(self.post(product=self.dust.pk, quantity="1.5", unit_price="400").status_code, 302)
        self.assertEqual(Purchase.objects.get().total, Decimal("600.00"))

    def test_edit_logs_old_and_new(self):
        p = self.make()
        self.client.post(reverse("purchase_edit", args=[p.pk]), self.form(date=p.date.isoformat(), quantity="100", unit_price="85"))
        e = AuditLog.objects.get(action="purchase.updated")
        self.assertEqual(e.detail["unit_price"], ["82.50", "85"])

    def test_unchanged_save_not_audited(self):
        p = self.make()
        self.client.post(reverse("purchase_edit", args=[p.pk]), self.form(date=p.date.isoformat(), quantity="100", unit_price="82.50", received_by="Yaw", reference=""))
        self.assertFalse(AuditLog.objects.filter(action="purchase.updated").exists())


class VoidTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def test_void_needs_a_reason_and_keeps_the_row(self):
        p = self.make()
        self.client.post(reverse("purchase_void", args=[p.pk]), {"reason": ""})
        p.refresh_from_db()
        self.assertFalse(p.is_void)
        self.client.post(reverse("purchase_void", args=[p.pk]), {"reason": "entered twice"})
        p.refresh_from_db()
        self.assertTrue(p.is_void)
        self.assertEqual((p.void_reason, p.voided_by), ("entered twice", self.admin))
        self.assertTrue(AuditLog.objects.filter(action="purchase.voided").exists())

    def test_void_record_cannot_be_edited_or_voided_again(self):
        p = self.make()
        self.client.post(reverse("purchase_void", args=[p.pk]), {"reason": "entered twice"})
        self.client.post(reverse("purchase_edit", args=[p.pk]), self.form(date=p.date.isoformat(), quantity="1"))
        p.refresh_from_db()
        self.assertEqual(p.quantity, Decimal("100.00"))
        self.client.post(reverse("purchase_void", args=[p.pk]), {"reason": "again"})
        self.assertEqual(AuditLog.objects.filter(action="purchase.voided").count(), 1)

    def test_void_is_post_only(self):
        p = self.make()
        self.assertEqual(self.client.get(reverse("purchase_void", args=[p.pk])).status_code, 405)

    def test_void_excluded_from_totals_but_shown_on_request(self):
        self.make()
        v = self.make(quantity=Decimal("10"))
        self.client.post(reverse("purchase_void", args=[v.pk]), {"reason": "mistake"})
        r = self.client.get(reverse("purchase_list"))
        self.assertEqual(r.context["spend"], Decimal("8250.00"))
        self.assertEqual(len(r.context["rows"]), 1)
        self.assertEqual(len(self.client.get(reverse("purchase_list") + "?void=1").context["rows"]), 2)

    def test_supplier_and_item_are_protected_from_deletion(self):
        from django.db.models import ProtectedError
        self.make()
        with self.assertRaises(ProtectedError):
            self.sup.delete()


class PermissionAndVisibilityTests(Base):
    def test_no_permissions_means_403_everywhere(self):
        self.client.force_login(self.staff)
        p = self.make()
        for name, args in (("purchase_list", []), ("purchase_add", []), ("purchase_edit", [p.pk])):
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 403, name)
        self.assertEqual(self.client.post(reverse("purchase_void", args=[p.pk]), {"reason": "x y z"}).status_code, 403)

    def test_view_only_user_has_no_buttons(self):
        self.give(self.staff, "procurement.view", "records.view_all")
        self.make()
        self.client.force_login(self.staff)
        html = self.client.get(reverse("purchase_list")).content.decode()
        self.assertNotIn(reverse("purchase_add"), html)
        self.assertEqual(self.client.post(reverse("purchase_add"), self.form()).status_code, 403)

    def test_without_view_all_a_user_sees_only_their_own(self):
        self.give(self.staff, "procurement.view", "procurement.add", "procurement.edit", "procurement.delete")
        mine, theirs = self.make(self.staff), self.make(self.other, quantity=Decimal("7"))
        self.client.force_login(self.staff)
        self.assertEqual([p.pk for p in self.client.get(reverse("purchase_list")).context["rows"]], [mine.pk])
        self.assertEqual(self.client.get(reverse("purchase_edit", args=[theirs.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("purchase_void", args=[theirs.pk]), {"reason": "abc def"}).status_code, 404)

    def test_view_all_shows_everyones(self):
        self.give(self.staff, "procurement.view", "records.view_all")
        self.make(self.staff), self.make(self.other)
        self.client.force_login(self.staff)
        self.assertEqual(len(self.client.get(reverse("purchase_list")).context["rows"]), 2)

    def test_export_needs_its_own_permission(self):
        self.give(self.staff, "procurement.view", "records.view_all")
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("purchase_list") + "?export=csv").status_code, 403)
        self.give(self.staff, "procurement.export")
        staff = User.objects.get(pk=self.staff.pk)
        self.client.force_login(staff)
        r = self.client.get(reverse("purchase_list") + "?export=csv")
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")

    def test_csv_blocks_formula_injection(self):
        self.make(notes="=HYPERLINK(\"http://x\")", reference="+1")
        self.client.force_login(self.admin)
        body = self.client.get(reverse("purchase_list") + "?export=csv").content.decode()
        self.assertIn("'=HYPERLINK", body)
        self.assertIn("'+1", body)


class ListTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def test_date_filter_defaults_to_last_30_days(self):
        old = timezone.localdate() - timedelta(days=45)
        self.make(date=old)
        self.make()
        self.assertEqual(len(self.client.get(reverse("purchase_list")).context["rows"]), 1)
        self.assertEqual(len(self.client.get(reverse("purchase_list") + f"?from={old}").context["rows"]), 2)

    def test_filter_by_item_and_supplier(self):
        other = Supplier.objects.create(name="Pit Co")
        self.make()
        self.make(product=self.dust, supplier=other, quantity=Decimal("3"), unit_price=Decimal("400"))
        r = self.client.get(reverse("purchase_list") + f"?item={self.dust.pk}")
        self.assertEqual([p.supplier for p in r.context["rows"]], [other])
        r = self.client.get(reverse("purchase_list") + f"?supplier={self.sup.pk}")
        self.assertEqual([p.product for p in r.context["rows"]], [self.cement])

    def test_bad_filter_values_do_not_crash(self):
        r = self.client.get(reverse("purchase_list") + "?from=nonsense&to=&item=abc&supplier=%27")
        self.assertEqual(r.status_code, 200)

    def test_price_history_change_and_sparkline(self):
        today = timezone.localdate()
        self.make(date=today - timedelta(days=2), unit_price=Decimal("80"))
        self.make(date=today - timedelta(days=1), unit_price=Decimal("88"))
        cement = [h for h in self.client.get(reverse("purchase_list")).context["history"] if h["product"] == self.cement][0]
        self.assertEqual(cement["change"], 10.0)
        self.assertIsNotNone(cement["spark"])

    def test_spend_by_supplier_scales_from_zero(self):
        other = Supplier.objects.create(name="Pit Co")
        self.make(quantity=Decimal("10"), unit_price=Decimal("10"))
        self.make(supplier=other, quantity=Decimal("5"), unit_price=Decimal("10"))
        pcts = [b["pct"] for b in self.client.get(reverse("purchase_list")).context["by_supplier"]]
        self.assertEqual(pcts, [100, 50])

    def test_sidebar_link_appears_only_with_permission(self):
        self.client.force_login(self.staff)
        self.assertNotIn(reverse("purchase_list"), self.client.get(reverse("home")).content.decode())
        self.give(self.staff, "procurement.view")
        self.client.force_login(User.objects.get(pk=self.staff.pk))
        self.assertIn(reverse("purchase_list"), self.client.get(reverse("home")).content.decode())
