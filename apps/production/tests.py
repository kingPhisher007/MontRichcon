from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts import services as acc
from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.masters.models import Machine, Product
from apps.stock import services as stock
from apps.stock.models import StockMovement

from .models import MachineDay, ProductionRecord


class Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password="Boss-pass-123")
        self.staff = User.objects.create_user("amma", password="Amma-pass-123")
        self.m1, self.m2, self.m3 = Machine.objects.order_by("name")
        self.block = Product.objects.get(name='Solid 5"')
        self.cement = Product.objects.get(role="cement")
        self.dust = Product.objects.get(role="quarry_dust")
        self.today = timezone.localdate()
        stock.adjust(self.admin, self.cement, 500, "opening", "counted")
        stock.adjust(self.admin, self.dust, 20, "opening", "counted")

    def give(self, *codes):
        for c in codes:
            acc.grant(self.admin, self.staff, c)
        self.staff = User.objects.get(pk=self.staff.pk)

    def level(self, product):
        return [r for r in stock.levels() if r["product"].pk == product.pk][0]

    def form(self, **kw):
        d = {"date": self.today.isoformat(), "machine": self.m1.pk, "product": self.block.pk, "good_blocks": "600", "rejected_blocks": "12",
             "cement_bags": "20", "dust_trips": "1.5", "crew": "Yaw, Kojo", "notes": ""}
        d.update(kw)
        return d

    def make(self, **kw):
        d = dict(date=self.today, machine=self.m1, product=self.block, good_blocks=100, rejected_blocks=0, cement_bags=Decimal("5"), dust_trips=Decimal("0"), created_by=self.admin)
        d.update(kw)
        return ProductionRecord.objects.create(**d)

    def down(self, **kw):
        d = dict(date=self.today, machine=self.m1, status="down", reason="breakdown", created_by=self.admin)
        d.update(kw)
        return MachineDay.objects.create(**d)


class RecordingTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def test_recording_moves_stock(self):
        r = self.client.post(reverse("production_add"), self.form())
        self.assertEqual(r.status_code, 302)
        b = self.level(self.block)
        self.assertEqual((b["on_hand"], b["curing"], b["available"]), (600, 600, 0))
        self.assertEqual(self.level(self.cement)["on_hand"], Decimal("480"))
        self.assertFalse([r for r in stock.levels() if r["product"].pk == self.dust.pk])  # dust is not kept in stock
        self.assertFalse(StockMovement.objects.filter(product=self.dust).exists())
        self.assertTrue(AuditLog.objects.filter(action="production.created").exists())

    def test_rejected_blocks_never_enter_stock(self):
        self.client.post(reverse("production_add"), self.form(good_blocks="0", rejected_blocks="30", cement_bags="0", dust_trips="0"))
        self.assertEqual(self.level(self.block)["on_hand"], 0)

    def test_curing_uses_the_setting(self):
        from apps.core import services as core
        core.set_setting(self.admin, "curing_days", "3")
        self.client.post(reverse("production_add"), self.form())
        self.assertEqual(self.level(self.block)["next_ready"], self.today + timedelta(days=3))

    def test_negative_raw_stock_warns_but_saves(self):
        r = self.client.post(reverse("production_add"), self.form(cement_bags="900"), follow=True)
        self.assertEqual(ProductionRecord.objects.count(), 1)
        self.assertContains(r, "below zero")

    def test_rules(self):
        self.assertContains(self.client.post(reverse("production_add"), self.form(good_blocks="0", rejected_blocks="0")), "downtime instead")
        self.assertContains(self.client.post(reverse("production_add"), self.form(date=(self.today + timedelta(days=1)).isoformat())), "future")
        self.assertContains(self.client.post(reverse("production_add"), self.form(cement_bags="-1")), "negative")
        self.assertContains(self.client.post(reverse("production_add"), self.form(good_blocks="-5")), "greater than or equal to 0")
        self.assertEqual(ProductionRecord.objects.count(), 0)

    def test_duplicate_machine_day_block_is_refused_friendly(self):
        self.client.post(reverse("production_add"), self.form())
        r = self.client.post(reverse("production_add"), self.form())
        self.assertContains(r, "already has a record")
        self.assertEqual(ProductionRecord.objects.count(), 1)

    def test_same_machine_may_make_two_blocks_in_a_day(self):
        self.client.post(reverse("production_add"), self.form())
        other = Product.objects.get(name='Hollow 6"')
        self.assertEqual(self.client.post(reverse("production_add"), self.form(product=other.pk)).status_code, 302)

    def test_raw_material_cannot_be_chosen_as_the_block(self):
        r = self.client.post(reverse("production_add"), self.form(product=self.cement.pk))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(ProductionRecord.objects.count(), 0)

    def test_retired_machine_not_offered(self):
        self.m3.is_active = False
        self.m3.save()
        self.assertEqual(self.client.post(reverse("production_add"), self.form(machine=self.m3.pk)).status_code, 200)

    def test_edit_replaces_stock_movements_and_audits_old_new(self):
        self.client.post(reverse("production_add"), self.form())
        rec = ProductionRecord.objects.get()
        self.client.post(reverse("production_edit", args=[rec.pk]), self.form(good_blocks="450", cement_bags="15"))
        self.assertEqual(self.level(self.block)["on_hand"], 450)
        self.assertEqual(self.level(self.cement)["on_hand"], Decimal("485"))
        self.assertEqual(AuditLog.objects.get(action="production.updated").detail["good_blocks"], [600, 450])

    def test_editing_crew_only_leaves_the_ledger_alone(self):
        from apps.stock.models import StockMovement
        self.client.post(reverse("production_add"), self.form())
        rec = ProductionRecord.objects.get()
        n = StockMovement.objects.count()
        self.client.post(reverse("production_edit", args=[rec.pk]), self.form(crew="Someone else"))
        self.assertEqual(StockMovement.objects.count(), n)

    def test_unchanged_save_writes_no_audit_row(self):
        self.client.post(reverse("production_add"), self.form())
        rec = ProductionRecord.objects.get()
        self.client.post(reverse("production_edit", args=[rec.pk]), self.form(cement_bags="20.00", dust_trips="1.50"))
        self.assertFalse(AuditLog.objects.filter(action="production.updated").exists())

    def test_void_undoes_stock_and_keeps_the_row(self):
        self.client.post(reverse("production_add"), self.form())
        rec = ProductionRecord.objects.get()
        self.client.post(reverse("production_void", args=[rec.pk]), {"reason": "wrong machine"})
        rec.refresh_from_db()
        self.assertTrue(rec.is_void)
        self.assertEqual(self.level(self.block)["on_hand"], 0)
        self.assertEqual(self.level(self.cement)["on_hand"], Decimal("500"))
        self.client.post(reverse("production_edit", args=[rec.pk]), self.form(good_blocks="1"))
        rec.refresh_from_db()
        self.assertEqual(rec.good_blocks, 600)

    def test_void_needs_a_reason(self):
        rec = self.make()
        self.client.post(reverse("production_void", args=[rec.pk]), {"reason": ""})
        rec.refresh_from_db()
        self.assertFalse(rec.is_void)

    def test_a_voided_slot_can_be_recorded_again(self):
        self.client.post(reverse("production_add"), self.form())
        rec = ProductionRecord.objects.get()
        self.client.post(reverse("production_void", args=[rec.pk]), {"reason": "wrong figures"})
        self.assertEqual(self.client.post(reverse("production_add"), self.form(good_blocks="550")).status_code, 302)
        self.assertEqual(self.level(self.block)["on_hand"], 550)

    def test_yield_is_blocks_per_bag(self):
        self.assertEqual(self.make(good_blocks=600, cement_bags=Decimal("20")).yield_per_bag, 30.0)
        self.assertIsNone(self.make(date=self.today - timedelta(days=1), cement_bags=Decimal("0")).yield_per_bag)


class DowntimeTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def data(self, **kw):
        d = {"date": self.today.isoformat(), "machine": self.m1.pk, "status": "down", "reason": "no_power", "hours_lost": "", "notes": ""}
        d.update(kw)
        return d

    def test_record_and_audit(self):
        self.assertEqual(self.client.post(reverse("downtime_add"), self.data()).status_code, 302)
        self.assertTrue(AuditLog.objects.filter(action="downtime.created").exists())

    def test_cannot_mark_down_when_production_exists(self):
        self.make()
        self.assertContains(self.client.post(reverse("downtime_add"), self.data()), "already recorded")

    def test_cannot_record_production_on_a_down_day(self):
        self.down()
        self.assertContains(self.client.post(reverse("production_add"), self.form()), "not working that day")

    def test_voiding_the_downtime_frees_the_day(self):
        d = self.down()
        self.client.post(reverse("downtime_void", args=[d.pk]), {"reason": "machine did run"})
        self.assertEqual(self.client.post(reverse("production_add"), self.form()).status_code, 302)

    def test_partial_needs_hours_between_0_and_24(self):
        self.assertContains(self.client.post(reverse("downtime_add"), self.data(status="partial")), "how many hours")
        self.assertContains(self.client.post(reverse("downtime_add"), self.data(status="partial", hours_lost="30")), "between 0 and 24")
        self.assertEqual(self.client.post(reverse("downtime_add"), self.data(status="partial", hours_lost="3.5")).status_code, 302)

    def test_one_entry_per_machine_day(self):
        self.client.post(reverse("downtime_add"), self.data())
        self.assertContains(self.client.post(reverse("downtime_add"), self.data(reason="rain")), "already has a downtime entry")

    def test_edit_void_flow(self):
        d = self.down()
        self.client.post(reverse("downtime_edit", args=[d.pk]), self.data(reason="rain"))
        d.refresh_from_db()
        self.assertEqual(d.reason, "rain")
        self.assertEqual(AuditLog.objects.get(action="downtime.updated").detail["reason"], ["breakdown", "rain"])
        self.client.post(reverse("downtime_void", args=[d.pk]), {"reason": "entered by mistake"})
        d.refresh_from_db()
        self.assertTrue(d.is_void)
        self.assertTrue(AuditLog.objects.filter(action="downtime.voided").exists())


class PermissionTests(Base):
    def test_blocked_without_permission(self):
        rec, d = self.make(), self.down(machine=self.m2)
        self.client.force_login(self.staff)
        for name, args in (("production_list", []), ("production_add", []), ("production_edit", [rec.pk]), ("downtime_list", []), ("downtime_add", []), ("downtime_edit", [d.pk])):
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 403, name)
        for name, pk in (("production_void", rec.pk), ("downtime_void", d.pk)):
            self.assertEqual(self.client.post(reverse(name, args=[pk]), {"reason": "abc def"}).status_code, 403)

    def test_view_only_has_no_buttons_and_cannot_post(self):
        self.give("production.view")
        self.client.force_login(self.staff)
        html = self.client.get(reverse("production_list")).content.decode()
        self.assertNotIn(reverse("production_add"), html)
        self.assertEqual(self.client.post(reverse("production_add"), self.form()).status_code, 403)

    def test_production_is_shared_not_own_records_only(self):
        self.give("production.view")
        self.make()
        self.client.force_login(self.staff)
        self.assertEqual(len(self.client.get(reverse("production_list")).context["rows"]), 1)

    def test_void_permission_is_separate_from_edit(self):
        self.give("production.view", "production.add", "production.edit")
        rec = self.make()
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(reverse("production_void", args=[rec.pk]), {"reason": "abc def"}).status_code, 403)


class ScreenTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def test_board_shows_worked_down_partial_and_not_entered(self):
        self.make()
        self.down(machine=self.m2)
        self.down(machine=self.m3, status="partial", reason="rain", hours_lost=Decimal("2"))
        board = self.client.get(reverse("production_list")).context["board"]
        last = {r["machine"].name: r["cells"][-1]["kind"] for r in board["rows"]}
        self.assertEqual(last, {"Machine 1": "worked", "Machine 2": "down", "Machine 3": "partial"})
        self.assertEqual(board["rows"][0]["blank"], 13)
        self.assertEqual(len(board["days"]), 14)

    def test_void_records_do_not_count_on_the_board_or_totals(self):
        rec = self.make(good_blocks=500)
        self.client.post(reverse("production_void", args=[rec.pk]), {"reason": "entered twice"})
        r = self.client.get(reverse("production_list"))
        self.assertEqual(r.context["good"], 0)
        self.assertEqual(r.context["board"]["rows"][0]["cells"][-1]["kind"], "blank")

    def test_totals_yield_and_per_machine(self):
        self.make(good_blocks=600, rejected_blocks=30, cement_bags=Decimal("20"))
        self.make(machine=self.m2, good_blocks=300, cement_bags=Decimal("20"))
        r = self.client.get(reverse("production_list"))
        self.assertEqual((r.context["good"], r.context["rejected"], r.context["yield"]), (900, 30, 22.5))
        self.assertEqual([(m["name"], m["yield"]) for m in r.context["per_machine"]], [("Machine 1", 30.0), ("Machine 2", 15.0)])
        self.assertEqual([b["pct"] for b in r.context["output_bars"]], [100, 50])
        self.assertEqual(r.context["reject_pct"], 3.2)

    def test_downtime_reasons_chart(self):
        self.down(machine=self.m1, reason="rain")
        self.down(machine=self.m2, reason="rain")
        self.down(machine=self.m3, reason="breakdown")
        r = self.client.get(reverse("production_list"))
        self.assertEqual([(b["label"], b["value"]) for b in r.context["reasons"]], [("Rain", 2), ("Breakdown", 1)])

    def test_daily_chart_has_14_days(self):
        self.make(good_blocks=400)
        d = self.client.get(reverse("production_list")).context["daily"]
        self.assertEqual((len(d["bars"]), d["total"], d["bars"][-1]["zero"]), (14, 400, False))

    def test_filters_and_bad_input(self):
        self.make()
        self.make(machine=self.m2)
        r = self.client.get(reverse("production_list") + f"?machine={self.m2.pk}")
        self.assertEqual([p.machine for p in r.context["rows"]], [self.m2])
        self.assertEqual(self.client.get(reverse("production_list") + "?from=bad&machine=x&product=%27").status_code, 200)
        self.assertEqual(self.client.get(reverse("downtime_list") + "?from=bad&machine=x").status_code, 200)

    def test_machines_with_records_cannot_be_deleted(self):
        from django.db.models import ProtectedError
        self.make()
        with self.assertRaises(ProtectedError):
            self.m1.delete()

    def test_home_shows_stock_panel_and_sidebar_links(self):
        html = self.client.get(reverse("home")).content.decode()
        self.assertIn("Blocks in stock", html)
        for name in ("production_list", "stock_overview"):
            self.assertIn(reverse(name), html)
        self.assertNotIn(reverse("downtime_list"), html)  # still reachable by address, but not in the menu
