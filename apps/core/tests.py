from decimal import Decimal

from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from django.urls import reverse

from apps.accounts import services as perm_services
from apps.accounts.models import User
from apps.audit.models import AuditLog

from . import services
from .decorators import feature_required


class Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password="Boss-pass-123")
        self.staff = User.objects.create_user("amma", password="Amma-pass-123")


class SettingsTests(Base):
    def test_defaults(self):
        self.assertEqual(services.get_setting("company_name"), "Mont Richcon Block Factory")
        self.assertEqual(services.get_setting("curing_days"), 2)
        self.assertEqual(services.get_setting("delivery_payout_rate"), Decimal("0.40"))

    def test_admin_changes_rate_and_it_is_audited(self):
        services.set_setting(self.admin, "delivery_payout_rate", "0.55")
        self.assertEqual(services.get_setting("delivery_payout_rate"), Decimal("0.55"))
        e = AuditLog.objects.get(action="setting.changed")
        self.assertEqual(e.detail["old"], "0.40")
        self.assertEqual(e.detail["new"], "0.55")

    def test_non_admin_cannot_change_even_with_every_grant(self):
        perm_services.apply_template(self.admin, self.staff, "manager")
        with self.assertRaises(PermissionDenied):
            services.set_setting(User.objects.get(pk=self.staff.pk), "delivery_payout_rate", "9")
        self.assertEqual(services.get_setting("delivery_payout_rate"), Decimal("0.40"))

    def test_bad_values_rejected(self):
        for key, bad in (("curing_days", "-1"), ("curing_days", "2.5"), ("delivery_payout_rate", "abc"),
                         ("delivery_payout_rate", "-0.1"), ("company_name", "  ")):
            with self.assertRaises(services.SettingError, msg=(key, bad)):
                services.set_setting(self.admin, key, bad)

    def test_unchanged_value_is_not_logged(self):
        services.set_setting(self.admin, "curing_days", "2")
        self.assertFalse(AuditLog.objects.filter(action="setting.changed").exists())

    def test_settings_page_admin_only(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("settings")).status_code, 403)
        self.assertEqual(self.client.post(reverse("settings"), {"curing_days": "9"}).status_code, 403)
        self.assertEqual(services.get_setting("curing_days"), 2)

    def test_settings_page_saves(self):
        self.client.force_login(self.admin)
        data = {"company_name": "Mont Richcon Block Factory", "currency": "GH₵", "curing_days": "3",
                "delivery_payout_rate": "0.40", "receipt_prefix": "RC",
                "production_pay_per_block": "0.00", "production_pay_per_bag": "0.00"}
        r = self.client.post(reverse("settings"), data)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(services.get_setting("curing_days"), 3)

    def test_settings_page_with_a_bad_value_saves_nothing_invalid(self):
        self.client.force_login(self.admin)
        data = {"company_name": "X", "currency": "GH₵", "curing_days": "abc",
                "delivery_payout_rate": "0.40", "receipt_prefix": "RC",
                "production_pay_per_block": "0.00", "production_pay_per_bag": "0.00"}
        r = self.client.post(reverse("settings"), data)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(services.get_setting("curing_days"), 2)


class FeatureTests(Base):
    def test_off_by_default(self):
        self.assertFalse(services.feature_enabled("payroll"))

    def test_admin_switches_on_and_off(self):
        services.set_feature(self.admin, "payroll", True)
        self.assertTrue(services.feature_enabled("payroll"))
        services.set_feature(self.admin, "payroll", False)
        self.assertFalse(services.feature_enabled("payroll"))
        self.assertEqual(AuditLog.objects.filter(action__startswith="feature.").count(), 2)

    def test_non_admin_cannot_switch(self):
        with self.assertRaises(PermissionDenied):
            services.set_feature(self.staff, "payroll", True)

    def test_unknown_plugin_rejected(self):
        with self.assertRaises(services.SettingError):
            services.set_feature(self.admin, "nope", True)

    def test_decorator_blocks_with_404_until_on(self):
        @feature_required("payroll")
        def view(request):
            return HttpResponse("ok")

        request = RequestFactory().get("/x")
        from django.http import Http404
        with self.assertRaises(Http404):
            view(request)
        services.set_feature(self.admin, "payroll", True)
        self.assertEqual(view(request).status_code, 200)

    def test_plugins_page_toggle(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("features"), {"key": "payroll", "enabled": "1"})
        self.assertTrue(services.feature_enabled("payroll"))

    def test_plugins_page_admin_only(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("features")).status_code, 403)


class HomeTests(Base):
    def test_requires_login(self):
        self.assertEqual(self.client.get(reverse("home")).status_code, 302)

    def test_loads_for_admin_and_staff(self):
        for u in (self.admin, self.staff):
            self.client.force_login(u)
            self.assertEqual(self.client.get(reverse("home")).status_code, 200)

    def test_login_page_loads(self):
        r = self.client.get(reverse("login"))
        self.assertContains(r, "Mont Richcon Block Factory")
