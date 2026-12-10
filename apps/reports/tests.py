from decimal import Decimal

from django.urls import reverse

from apps.accounts import services as acc
from apps.core.models import SiteSetting
from apps.expenses.models import Expense
from apps.masters.models import ExpenseCategory, Machine, Product, Supplier
from apps.orders.models import Order
from apps.orders.tests import Base
from apps.procurement.models import Purchase
from apps.production.models import MachineDay, ProductionRecord

from . import services


class ReportBase(Base):
    def setUp(self):
        super().setUp()
        self.m1 = Machine.objects.get(name="Machine 1")
        self.cement = Product.objects.get(role="cement")
        self.dust = Product.objects.get(role="quarry_dust")

    def day_of_business(self):
        # order 100 x 10 = 1000, 400 paid in cash, delivered by a separate record
        o = self.place(pay_amount="400", lines=((None, 100, "10.00"),))
        self.client.force_login(self.admin)
        self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o))
        Expense.objects.create(date=self.today, category=ExpenseCategory.objects.get(name="Fuel"), description="Diesel", amount=Decimal("50"), paid_by="Kofi")
        sup = Supplier.objects.create(name="Dangote depot")
        Purchase.objects.create(date=self.today, supplier=sup, product=self.cement, quantity=Decimal("10"), unit_price=Decimal("90"), total=Decimal("900"), received_by="Kofi")
        ProductionRecord.objects.create(date=self.today, machine=self.m1, product=self.b5, good_blocks=300, rejected_blocks=10, cement_bags=Decimal("6"), dust_trips=Decimal("1"))
        return o


class DailyTests(ReportBase):
    def test_figures_add_up(self):
        self.day_of_business()
        s = services.daily(self.today)
        self.assertEqual(s["received"], Decimal("400.00"))
        self.assertEqual(s["by_method"]["Cash"], Decimal("400.00"))
        self.assertEqual(s["spent"], Decimal("950.00"))  # 50 expense + 900 cement bought
        self.assertEqual(s["by_category"]["Cement and quarry dust bought"], Decimal("900.00"))
        self.assertEqual(s["good"], 300)
        self.assertEqual(s["out_blocks"], 100)
        self.assertEqual(s["delivery_payout"], Decimal("40.00"))  # 100 x 0.40
        self.assertEqual(s["net"], Decimal("400") - Decimal("950") - Decimal("40"))

    def test_production_pay_rule_is_configurable(self):
        self.day_of_business()
        SiteSetting.objects.create(key="production_pay_per_block", value="0.10")
        s = services.daily(self.today)
        self.assertEqual(s["production_pay"], Decimal("30.00"))
        self.assertEqual(s["labour"], Decimal("70.00"))
        self.assertTrue(services.pay_rule_is_set())

    def test_void_records_do_not_count(self):
        o = self.day_of_business()
        p = o.payments.get()
        p.is_void = True
        p.save()
        Expense.objects.update(is_void=True)
        s = services.daily(self.today)
        self.assertEqual(s["received"], 0)
        self.assertEqual(s["by_category"].get("Fuel"), None)

    def test_machine_that_did_not_work_is_shown(self):
        m2 = Machine.objects.get(name="Machine 2")
        MachineDay.objects.create(date=self.today, machine=m2, status="down", reason="breakdown")
        s = services.daily(self.today)
        row = next(r for r in s["machines"] if r["name"] == "Machine 2")
        self.assertIn("Did not work", row["note"])

    def test_page_for_admin_shows_costs(self):
        self.day_of_business()
        r = self.client.get(reverse("daily_summary"))
        self.assertContains(r, "Net for the day")
        self.assertContains(r, "Labour pay")

    def test_page_hides_costs_without_the_permission(self):
        self.day_of_business()
        self.give(self.staff, "reports.view")
        self.client.force_login(self.staff)
        r = self.client.get(reverse("daily_summary"))
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "Net for the day")
        self.assertNotContains(r, "Money spent")
        self.assertNotContains(r, "Labour pay")

    def test_needs_reports_view(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("daily_summary")).status_code, 403)

    def test_bad_date_falls_back_to_today(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("daily_summary"), {"date": "nonsense"}).status_code, 200)

    def test_future_date_is_capped_at_today(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("daily_summary"), {"date": "2999-01-01"})
        self.assertEqual(r.context["d"], self.today)


class ReportTests(ReportBase):
    def test_every_report_opens_for_admin(self):
        self.day_of_business()
        self.client.force_login(self.admin)
        for key in services.REPORTS:
            r = self.client.get(reverse("report_view", args=[key]))
            self.assertEqual(r.status_code, 200, key)

    def test_every_report_exports_csv(self):
        self.day_of_business()
        self.client.force_login(self.admin)
        for key in services.REPORTS:
            r = self.client.get(reverse("report_view", args=[key]), {"export": "csv"})
            self.assertEqual(r.status_code, 200, key)
            self.assertIn("text/csv", r["Content-Type"])

    def test_sales_report_lists_the_payment_with_receipt(self):
        o = self.day_of_business()
        data = services.r_sales(self.today, self.today)
        self.assertEqual(len(data["rows"]), 1)
        self.assertEqual(data["rows"][0][1], o.payments.get().receipt.number)
        self.assertEqual(data["totals"][-1], Decimal("400.00"))

    def test_unpaid_report_groups_by_customer(self):
        self.day_of_business()
        self.place(lines=((None, 50, "10.00"),))  # second order, same customer name, nothing paid
        data = services.r_unpaid(self.today, self.today)
        self.assertEqual(len(data["rows"]), 1)
        self.assertEqual(data["rows"][0][2], 2)
        self.assertEqual(data["rows"][0][5], Decimal("1100.00"))  # 600 + 500

    def test_cancelled_orders_are_not_owed(self):
        o = self.place(lines=((None, 50, "10.00"),))
        Order.objects.filter(pk=o.pk).update(is_void=True)
        self.assertEqual(services.r_unpaid(self.today, self.today)["rows"], [])

    def test_production_report_has_yield(self):
        self.day_of_business()
        data = services.r_production(self.today, self.today)
        self.assertEqual(data["rows"][0][6], Decimal("50.00"))  # 300 / 6

    def test_materials_report_compares_bought_and_used(self):
        self.day_of_business()
        rows = services.r_materials(self.today, self.today)["rows"]
        cement = rows[0]
        self.assertEqual((cement[1], cement[2], cement[3]), (Decimal("10"), Decimal("6"), Decimal("4")))

    def test_stock_report_balances(self):
        self.day_of_business()
        row = next(r for r in services.r_stock(self.today, self.today)["rows"] if r[0] == 'Hollow 5"')
        self.assertEqual(row[1] + row[2] - row[3], row[4])

    def test_money_by_day_matches_the_daily_summary(self):
        self.day_of_business()
        s = services.daily(self.today)
        row = services.r_money(self.today, self.today)["rows"][0]
        self.assertEqual(row[5], s["net"])

    def test_cost_reports_are_closed_to_people_without_the_permission(self):
        self.give(self.staff, "reports.view", "reports.export")
        self.client.force_login(self.staff)
        for key in ("expenses", "labour", "money", "materials"):
            self.assertEqual(self.client.get(reverse("report_view", args=[key])).status_code, 403, key)
        self.assertEqual(self.client.get(reverse("report_view", args=["sales"])).status_code, 200)
        listing = self.client.get(reverse("report_list"))
        self.assertNotContains(listing, "Labour pay")

    def test_csv_needs_the_export_permission(self):
        self.give(self.staff, "reports.view")
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("report_view", args=["sales"]), {"export": "csv"}).status_code, 403)
        self.assertNotContains(self.client.get(reverse("report_view", args=["sales"])), "Download for Excel")

    def test_unknown_report_is_404(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("report_view", args=["nope"])).status_code, 404)

    def test_reversed_dates_are_swapped(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("report_view", args=["sales"]), {"from": "2026-12-10", "to": "2026-12-01"})
        self.assertEqual(r.status_code, 200)
        self.assertLess(r.context["date_from"], r.context["date_to"])

    def test_export_is_audited(self):
        from apps.audit.models import AuditLog
        self.client.force_login(self.admin)
        self.client.get(reverse("report_view", args=["sales"]), {"export": "csv"})
        self.assertTrue(AuditLog.objects.filter(action="report.exported").exists())

    def test_home_shows_today_tiles(self):
        self.day_of_business()
        self.client.force_login(self.admin)
        r = self.client.get(reverse("home"))
        self.assertContains(r, "Received today")
        self.assertContains(r, "Still owed to us")

    def test_menu_has_reports_group(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("home"))
        self.assertContains(r, "Daily summary")
        self.assertContains(r, "Receipts")
