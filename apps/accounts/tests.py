from django.core.exceptions import PermissionDenied
from django.test import TestCase
from django.urls import reverse

from apps.audit.models import AuditLog

from . import services
from .models import User, UserPermission
from .permissions import BY_CODE, CATALOG


class Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password="Boss-pass-123")
        self.staff = User.objects.create_user("amma", password="Amma-pass-123")


class CatalogTests(TestCase):
    def test_catalog_codes_are_unique(self):
        codes = [p.code for p in CATALOG]
        self.assertEqual(len(codes), len(set(codes)))

    def test_only_receipts_are_limitable(self):
        limitable = {p.code for p in CATALOG if p.limitable}
        self.assertEqual(limitable, {"receipts.issue", "receipts.reprint"})

    def test_settings_and_users_are_admin_only(self):
        self.assertTrue(BY_CODE["settings.manage"].admin_only)
        self.assertTrue(BY_CODE["users.manage"].admin_only)


class CheckingTests(Base):
    def test_admin_can_do_everything(self):
        for p in CATALOG:
            self.assertTrue(services.has_perm_code(self.admin, p.code), p.code)

    def test_staff_has_nothing_by_default(self):
        self.assertFalse(services.has_perm_code(self.staff, "orders.add"))

    def test_grant_and_revoke(self):
        services.grant(self.admin, self.staff, "orders.add")
        self.assertTrue(services.has_perm_code(User.objects.get(pk=self.staff.pk), "orders.add"))
        services.revoke(self.admin, self.staff, "orders.add")
        self.assertFalse(services.has_perm_code(User.objects.get(pk=self.staff.pk), "orders.add"))

    def test_admin_only_cannot_be_granted(self):
        with self.assertRaises(services.PermissionError_):
            services.grant(self.admin, self.staff, "settings.manage")

    def test_admin_only_ignored_even_if_row_forced_in(self):
        UserPermission.objects.create(user=self.staff, code="users.manage")
        self.assertFalse(services.has_perm_code(User.objects.get(pk=self.staff.pk), "users.manage"))

    def test_unknown_code_rejected(self):
        with self.assertRaises(services.PermissionError_):
            services.grant(self.admin, self.staff, "nonsense.thing")

    def test_only_admin_can_grant(self):
        with self.assertRaises(PermissionDenied):
            services.grant(self.staff, self.staff, "orders.add")

    def test_inactive_user_has_no_permissions(self):
        services.grant(self.admin, self.staff, "orders.add")
        self.staff.is_active = False
        self.staff.save()
        self.assertFalse(services.has_perm_code(User.objects.get(pk=self.staff.pk), "orders.add"))


class LimitedUseTests(Base):
    def test_countdown_then_stops(self):
        services.grant(self.admin, self.staff, "receipts.issue", uses=2)
        u = User.objects.get(pk=self.staff.pk)
        self.assertTrue(services.consume(u, "receipts.issue"))
        self.assertTrue(services.consume(u, "receipts.issue"))
        self.assertFalse(services.consume(u, "receipts.issue"))
        self.assertFalse(services.has_perm_code(User.objects.get(pk=self.staff.pk), "receipts.issue"))
        self.assertEqual(services.uses_left(u, "receipts.issue"), 0)

    def test_regrant_resets_the_count(self):
        services.grant(self.admin, self.staff, "receipts.issue", uses=1)
        services.consume(User.objects.get(pk=self.staff.pk), "receipts.issue")
        services.grant(self.admin, self.staff, "receipts.issue", uses=3)
        self.assertEqual(services.uses_left(self.staff, "receipts.issue"), 3)

    def test_every_use_is_audited(self):
        services.grant(self.admin, self.staff, "receipts.issue", uses=2)
        services.consume(User.objects.get(pk=self.staff.pk), "receipts.issue")
        self.assertEqual(AuditLog.objects.filter(action="permission.used", username="amma").count(), 1)

    def test_permanent_permission_never_counts_down(self):
        services.grant(self.admin, self.staff, "orders.add")
        u = User.objects.get(pk=self.staff.pk)
        for _ in range(5):
            self.assertTrue(services.consume(u, "orders.add"))
        self.assertIsNone(services.uses_left(u, "orders.add"))

    def test_receipt_permission_without_count_is_unlimited(self):
        services.grant(self.admin, self.staff, "receipts.issue")
        u = User.objects.get(pk=self.staff.pk)
        self.assertTrue(services.consume(u, "receipts.issue"))
        self.assertIsNone(services.uses_left(u, "receipts.issue"))

    def test_count_not_allowed_on_permanent_permission(self):
        with self.assertRaises(services.PermissionError_):
            services.grant(self.admin, self.staff, "orders.add", uses=3)

    def test_bad_counts_rejected(self):
        for bad in (0, -1):
            with self.assertRaises(services.PermissionError_):
                services.grant(self.admin, self.staff, "receipts.issue", uses=bad)

    def test_admin_use_is_never_counted(self):
        self.assertTrue(services.consume(self.admin, "receipts.issue"))
        self.assertIsNone(services.uses_left(self.admin, "receipts.issue"))

    def test_consume_without_grant_fails(self):
        self.assertFalse(services.consume(self.staff, "receipts.issue"))


class SetPermissionsTests(Base):
    def test_sets_exact_list_and_revokes_the_rest(self):
        services.grant(self.admin, self.staff, "orders.add")
        services.grant(self.admin, self.staff, "orders.edit")
        services.set_permissions(self.admin, self.staff, {"orders.add": None, "orders.view": None})
        codes = set(self.staff.grants.values_list("code", flat=True))
        self.assertEqual(codes, {"orders.add", "orders.view"})

    def test_unchanged_count_keeps_remaining(self):
        services.grant(self.admin, self.staff, "receipts.issue", uses=5)
        services.consume(User.objects.get(pk=self.staff.pk), "receipts.issue")  # 4 left
        services.set_permissions(self.admin, self.staff, {"receipts.issue": 4})
        self.assertEqual(services.uses_left(self.staff, "receipts.issue"), 4)

    def test_used_up_stays_used_up_when_sent_back_as_zero(self):
        services.grant(self.admin, self.staff, "receipts.issue", uses=1)
        services.consume(User.objects.get(pk=self.staff.pk), "receipts.issue")
        services.set_permissions(self.admin, self.staff, {"receipts.issue": 0})
        self.assertEqual(services.uses_left(self.staff, "receipts.issue"), 0)

    def test_invalid_input_changes_nothing(self):
        services.grant(self.admin, self.staff, "orders.add")
        with self.assertRaises(services.PermissionError_):
            services.set_permissions(self.admin, self.staff, {"orders.view": None, "settings.manage": None})
        self.assertEqual(set(self.staff.grants.values_list("code", flat=True)), {"orders.add"})

    def test_cannot_set_permissions_for_an_admin(self):
        with self.assertRaises(services.PermissionError_):
            services.set_permissions(self.admin, self.admin, {"orders.add": None})

    def test_template_adds_without_removing(self):
        services.grant(self.admin, self.staff, "stock.view")
        services.apply_template(self.admin, self.staff, "driver")
        codes = set(self.staff.grants.values_list("code", flat=True))
        self.assertTrue({"stock.view", "deliveries.complete", "orders.view"} <= codes)
        self.assertEqual(User.objects.get(pk=self.staff.pk).role_template, "driver")

    def test_manager_template_has_no_admin_only_permissions(self):
        services.apply_template(self.admin, self.staff, "manager")
        codes = set(self.staff.grants.values_list("code", flat=True))
        self.assertNotIn("users.manage", codes)
        self.assertNotIn("settings.manage", codes)


class ViewTests(Base):
    def test_anonymous_is_sent_to_login(self):
        r = self.client.get(reverse("user_list"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/accounts/login/", r["Location"])

    def test_staff_cannot_open_user_pages(self):
        self.client.force_login(self.staff)
        for name in ("user_list", "user_create"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)
        self.assertEqual(self.client.get(reverse("user_edit", args=[self.admin.pk])).status_code, 403)

    def test_staff_cannot_post_permissions_to_themselves(self):
        self.client.force_login(self.staff)
        r = self.client.post(reverse("user_edit", args=[self.staff.pk]), {"action": "permissions", "perm_orders.add": "on"})
        self.assertEqual(r.status_code, 403)
        self.assertFalse(self.staff.grants.exists())

    def test_admin_creates_user_and_it_is_audited(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("user_create"), {
            "username": "kofi", "first_name": "Kofi", "last_name": "Mensah", "phone": "0244000000",
            "password1": "Kofi-strong-pass-9", "password2": "Kofi-strong-pass-9"})
        self.assertEqual(r.status_code, 302)
        kofi = User.objects.get(username="kofi")
        self.assertFalse(kofi.is_superuser)
        self.assertTrue(AuditLog.objects.filter(action="user.created", target_repr="kofi", username="boss").exists())

    def test_weak_password_rejected(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("user_create"), {"username": "x1", "password1": "12345678", "password2": "12345678"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="x1").exists())

    def test_admin_saves_permission_matrix_with_receipt_count(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("user_edit", args=[self.staff.pk]), {
            "action": "permissions", "perm_orders.add": "on", "perm_receipts.issue": "on", "uses_receipts.issue": "3"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(set(self.staff.grants.values_list("code", flat=True)), {"orders.add", "receipts.issue"})
        self.assertEqual(services.uses_left(self.staff, "receipts.issue"), 3)

    def test_non_numeric_count_is_rejected(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("user_edit", args=[self.staff.pk]), {
            "action": "permissions", "perm_receipts.issue": "on", "uses_receipts.issue": "abc"})
        self.assertFalse(self.staff.grants.exists())

    def test_admin_cannot_deactivate_self(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("user_edit", args=[self.admin.pk]), {
            "action": "profile", "first_name": "", "last_name": "", "phone": ""})  # is_active missing = unticked
        self.assertTrue(User.objects.get(pk=self.admin.pk).is_active)

    def test_password_reset_by_admin_is_audited_without_the_password(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("user_edit", args=[self.staff.pk]), {
            "action": "password", "new_password1": "Brand-new-pass-77", "new_password2": "Brand-new-pass-77"})
        self.assertTrue(User.objects.get(pk=self.staff.pk).check_password("Brand-new-pass-77"))
        entry = AuditLog.objects.get(action="user.password_reset")
        self.assertNotIn("Brand-new", str(entry.detail) + entry.target_repr)

    def test_logout_requires_post(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)

    def test_failed_login_is_audited_without_password(self):
        self.client.post(reverse("login"), {"username": "amma", "password": "wrong-pass-xyz"})
        entry = AuditLog.objects.get(action="login_failed")
        self.assertEqual(entry.username, "amma")
        self.assertNotIn("wrong-pass-xyz", str(entry.detail))

    def test_login_is_audited(self):
        self.client.post(reverse("login"), {"username": "amma", "password": "Amma-pass-123"})
        self.assertTrue(AuditLog.objects.filter(action="login", username="amma").exists())


class PageRenderTests(Base):
    """Every admin page must actually render (catches template mistakes)."""

    def test_admin_pages_render(self):
        services.grant(self.admin, self.staff, "receipts.issue", uses=1)
        services.consume(User.objects.get(pk=self.staff.pk), "receipts.issue")  # now used up
        self.client.force_login(self.admin)
        for url in (reverse("user_list"), reverse("user_create"), reverse("user_edit", args=[self.staff.pk]),
                    reverse("user_edit", args=[self.admin.pk]), reverse("audit_list"),
                    reverse("settings"), reverse("features"), reverse("home")):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_used_up_is_shown_on_the_permission_screen(self):
        services.grant(self.admin, self.staff, "receipts.issue", uses=1)
        services.consume(User.objects.get(pk=self.staff.pk), "receipts.issue")
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("user_edit", args=[self.staff.pk])), "used up")
