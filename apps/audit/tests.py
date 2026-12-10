from django.test import TestCase
from django.urls import reverse

from apps.accounts import services
from apps.accounts.models import User

from . import service
from .models import AuditError, AuditLog


class AppendOnlyTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password="Boss-pass-123")
        self.entry = service.log(self.admin, "test.action", target=self.admin, detail={"a": 1})

    def test_log_records_user_target_and_detail(self):
        self.assertEqual(self.entry.username, "boss")
        self.assertEqual(self.entry.target_repr, "boss")
        self.assertEqual(self.entry.detail, {"a": 1})

    def test_cannot_change_a_record(self):
        self.entry.action = "tampered"
        with self.assertRaises(AuditError):
            self.entry.save()

    def test_cannot_delete_a_record(self):
        with self.assertRaises(AuditError):
            self.entry.delete()

    def test_cannot_bulk_update_or_delete(self):
        with self.assertRaises(AuditError):
            AuditLog.objects.all().update(action="x")
        with self.assertRaises(AuditError):
            AuditLog.objects.all().delete()
        self.assertEqual(AuditLog.objects.get(pk=self.entry.pk).action, "test.action")

    def test_username_survives_user_deletion(self):
        other = User.objects.create_user("temp", password="Temp-pass-123")
        e = service.log(other, "x.y")
        other.delete()
        e.refresh_from_db()
        self.assertEqual(e.username, "temp")
        self.assertIsNone(e.user)

    def test_diff_helper(self):
        self.assertEqual(service.diff({"a": 1, "b": 2}, {"a": 1, "b": 3}), {"b": [2, 3]})


class ViewTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password="Boss-pass-123")
        self.staff = User.objects.create_user("amma", password="Amma-pass-123")

    def test_staff_without_permission_gets_403(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("audit_list")).status_code, 403)

    def test_staff_with_permission_can_view(self):
        services.grant(self.admin, self.staff, "audit.view")
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("audit_list")).status_code, 200)

    def test_filter_by_user(self):
        service.log(self.admin, "one.thing")
        self.client.force_login(self.admin)
        r = self.client.get(reverse("audit_list"), {"user": "boss", "action": "one.thing"})
        self.assertContains(r, "one.thing")
