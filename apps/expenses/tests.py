from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts import services as acc
from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.masters.models import ExpenseCategory

from .models import Expense


class Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password="Boss-pass-123")
        self.staff = User.objects.create_user("amma", password="Amma-pass-123")
        self.other = User.objects.create_user("kojo", password="Kojo-pass-123")
        self.fuel = ExpenseCategory.objects.get(name="Fuel")
        self.tools = ExpenseCategory.objects.get(name="Tools")

    def give(self, user, *codes):
        for c in codes:
            acc.grant(self.admin, user, c)

    def make(self, user=None, **kw):
        data = dict(category=self.fuel, description="Diesel", amount=Decimal("200"), paid_by="Yaw", created_by=user or self.admin)
        data.update(kw)
        return Expense.objects.create(**data)

    def form(self, **kw):
        data = {"date": timezone.localdate().isoformat(), "category": self.fuel.pk, "description": "Diesel", "amount": "150.50", "paid_by": "Yaw"}
        data.update(kw)
        return data


class RecordTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def test_record_and_audit(self):
        self.assertEqual(self.client.post(reverse("expense_add"), self.form()).status_code, 302)
        e = Expense.objects.get()
        self.assertEqual((e.amount, e.created_by), (Decimal("150.50"), self.admin))
        self.assertTrue(AuditLog.objects.filter(action="expense.created", target_id=str(e.pk)).exists())

    def test_rules(self):
        self.assertContains(self.client.post(reverse("expense_add"), self.form(amount="0")), "more than zero")
        self.assertContains(self.client.post(reverse("expense_add"), self.form(date=(timezone.localdate() + timedelta(days=2)).isoformat())), "future")
        self.assertContains(self.client.post(reverse("expense_add"), self.form(description="")), "required")
        self.assertFalse(Expense.objects.exists())

    def test_retired_category_not_offered_for_new_expenses(self):
        self.tools.is_active = False
        self.tools.save()
        self.assertEqual(self.client.post(reverse("expense_add"), self.form(category=self.tools.pk)).status_code, 200)

    def test_old_expense_keeps_a_retired_category(self):
        e = self.make(category=self.tools)
        self.tools.is_active = False
        self.tools.save()
        r = self.client.post(reverse("expense_edit", args=[e.pk]), self.form(category=self.tools.pk, date=e.date.isoformat(), description="Spade"))
        self.assertEqual(r.status_code, 302)

    def test_edit_logs_old_and_new(self):
        e = self.make()
        self.client.post(reverse("expense_edit", args=[e.pk]), self.form(date=e.date.isoformat(), amount="210"))
        self.assertEqual(AuditLog.objects.get(action="expense.updated").detail["amount"], ["200.00", "210"])

    def test_void_flow(self):
        e = self.make()
        self.client.post(reverse("expense_void", args=[e.pk]), {"reason": ""})
        e.refresh_from_db()
        self.assertFalse(e.is_void)
        self.client.post(reverse("expense_void", args=[e.pk]), {"reason": "wrong day"})
        e.refresh_from_db()
        self.assertTrue(e.is_void)
        self.assertTrue(AuditLog.objects.filter(action="expense.voided").exists())
        self.client.post(reverse("expense_edit", args=[e.pk]), self.form(date=e.date.isoformat(), amount="1"))
        e.refresh_from_db()
        self.assertEqual(e.amount, Decimal("200.00"))

    def test_category_with_expenses_cannot_be_deleted(self):
        from django.db.models import ProtectedError
        self.make()
        with self.assertRaises(ProtectedError):
            self.fuel.delete()


class PermissionTests(Base):
    def test_blocked_without_permission(self):
        e = self.make()
        self.client.force_login(self.staff)
        for name, args in (("expense_list", []), ("expense_add", []), ("expense_edit", [e.pk])):
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 403, name)
        self.assertEqual(self.client.post(reverse("expense_void", args=[e.pk]), {"reason": "abc def"}).status_code, 403)

    def test_own_records_only_without_view_all(self):
        self.give(self.staff, "expenses.view", "expenses.add", "expenses.edit")
        mine, theirs = self.make(self.staff), self.make(self.other, description="Boots")
        self.client.force_login(self.staff)
        self.assertEqual([e.pk for e in self.client.get(reverse("expense_list")).context["rows"]], [mine.pk])
        self.assertEqual(self.client.get(reverse("expense_edit", args=[theirs.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("expense_list")).context["month_total"], Decimal("200.00"))

    def test_view_all_sees_totals_of_everyone(self):
        self.give(self.staff, "expenses.view", "records.view_all")
        self.make(self.staff), self.make(self.other)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("expense_list")).context["month_total"], Decimal("400.00"))

    def test_export_permission_and_injection_guard(self):
        self.make(description="=cmd|' /C calc'!A0")
        self.give(self.staff, "expenses.view", "records.view_all")
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("expense_list") + "?export=csv").status_code, 403)
        self.client.force_login(self.admin)
        self.assertIn("'=cmd", self.client.get(reverse("expense_list") + "?export=csv").content.decode())

    def test_manage_categories_is_separate_from_recording(self):
        self.give(self.staff, "expenses.view", "expenses.add", "expenses.edit")
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(reverse("master_add", args=["expense_category"]), {"name": "Water"}).status_code, 403)


class TotalsAndChartTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def test_totals_exclude_void(self):
        self.make(amount=Decimal("100"))
        v = self.make(amount=Decimal("900"))
        self.client.post(reverse("expense_void", args=[v.pk]), {"reason": "mistake"})
        r = self.client.get(reverse("expense_list"))
        self.assertEqual((r.context["range_total"], r.context["today_total"]), (Decimal("100.00"), Decimal("100.00")))

    def test_by_category_bars_scale_from_zero(self):
        self.make(amount=Decimal("100"))
        self.make(category=self.tools, amount=Decimal("25"))
        r = self.client.get(reverse("expense_list"))
        self.assertEqual([(b["label"], b["pct"]) for b in r.context["by_category"]], [("Fuel", 100), ("Tools", 25)])

    def test_weekly_chart_has_eight_weeks_and_buckets_on_monday(self):
        today = timezone.localdate()
        monday = today - timedelta(days=today.weekday())
        self.make(amount=Decimal("50"), date=monday)
        self.make(amount=Decimal("30"), date=monday - timedelta(days=1))
        bars = self.client.get(reverse("expense_list")).context["weekly"]["bars"]
        self.assertEqual(len(bars), 8)
        self.assertEqual([b["zero"] for b in bars[-2:]], [False, False])
        self.assertTrue(all(b["zero"] for b in bars[:6]))

    def test_filters(self):
        self.make(description="Diesel")
        self.make(category=self.tools, description="Spade")
        url = reverse("expense_list")
        self.assertEqual([e.description for e in self.client.get(url + f"?category={self.tools.pk}").context["rows"]], ["Spade"])
        self.assertEqual([e.description for e in self.client.get(url + "?q=dies").context["rows"]], ["Diesel"])
        self.assertEqual(self.client.get(url + "?from=bad&to=&category=x").status_code, 200)


class NoFalseAuditTests(Base):
    def test_unchanged_save_writes_no_audit_row(self):
        self.client.force_login(self.admin)
        e = self.make()
        self.client.post(reverse("expense_edit", args=[e.pk]), self.form(date=e.date.isoformat(), amount="200.00"))
        self.assertFalse(AuditLog.objects.filter(action="expense.updated").exists())


class DefaultRangeTests(Base):
    def test_default_range_is_last_30_days_even_on_the_first_of_a_month(self):
        self.client.force_login(self.admin)
        self.make(date=timezone.localdate() - timedelta(days=29))
        self.make(date=timezone.localdate() - timedelta(days=31))
        r = self.client.get(reverse("expense_list"))
        self.assertEqual(len(r.context["rows"]), 1)
