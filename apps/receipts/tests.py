from decimal import Decimal

from django.urls import reverse

from apps.accounts import services as acc
from apps.audit.models import AuditLog
from apps.core.models import SiteSetting
from apps.orders.models import Delivery, Payment
from apps.orders.tests import Base

from .models import PrintLog, Receipt


class ReceiptTests(Base):
    def pay(self, order, amount="100.00"):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("order_pay", args=[order.pk]), {"amount": amount, "method": "cash", "date": self.today.isoformat(), "reference": ""})
        self.assertEqual(r.status_code, 302)
        return Payment.objects.latest("id")

    def order_with_payment(self, paid="200"):
        o = self.place(pay_amount=paid, lines=((None, 100, "10.00"),))
        return o, o.payments.get()

    def test_payment_gets_a_receipt_number(self):
        o, p = self.order_with_payment()
        self.assertEqual(p.receipt.number, f"RC-{p.receipt.pk:05d}")

    def test_numbers_run_without_gaps(self):
        o = self.place(lines=((None, 100, "10.00"),))
        a, b, c = self.pay(o, "100"), self.pay(o, "100"), self.pay(o, "100")
        ids = [x.receipt.pk for x in (a, b, c)]
        self.assertEqual(ids, list(range(ids[0], ids[0] + 3)))

    def test_prefix_setting_is_used(self):
        SiteSetting.objects.create(key="receipt_prefix", value="MRB")
        _, p = self.order_with_payment()
        self.assertTrue(p.receipt.number.startswith("MRB-"))

    def test_sale_payment_has_a_receipt(self):
        o = self.place(kind="sale", pay_amount="1000", lines=((None, 100, "10.00"),))
        self.assertTrue(Receipt.objects.filter(payment__order=o).exists())

    def test_first_print_is_original_and_second_is_duplicate(self):
        _, p = self.order_with_payment()
        self.client.force_login(self.admin)
        r1 = self.client.post(reverse("receipt_print", args=[p.receipt.pk]))
        self.assertEqual(r1.status_code, 200)
        self.assertNotContains(r1, "DUPLICATE: copy")
        r2 = self.client.post(reverse("receipt_print", args=[p.receipt.pk]))
        self.assertContains(r2, "DUPLICATE: copy 2")
        self.assertEqual(list(PrintLog.objects.order_by("copy_no").values_list("copy_no", flat=True)), [1, 2])
        self.assertTrue(AuditLog.objects.filter(action="document.printed").exists())

    def test_printing_needs_post(self):
        _, p = self.order_with_payment()
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("receipt_print", args=[p.receipt.pk])).status_code, 405)

    def test_limited_issue_count_runs_out(self):
        o = self.place(lines=((None, 100, "10.00"),))
        p1, p2 = self.pay(o, "100"), self.pay(o, "100")
        self.give(self.staff, "receipts.view", "records.view_all")
        acc.grant(self.admin, self.staff, "receipts.issue", uses=1)
        self.client.force_login(self.staff)
        ok = self.client.post(reverse("receipt_print", args=[p1.receipt.pk]))
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(acc.uses_left(self.staff, "receipts.issue"), 0)
        refused = self.client.post(reverse("receipt_print", args=[p2.receipt.pk]), follow=True)
        self.assertContains(refused, "run out")
        self.assertFalse(PrintLog.objects.filter(object_id=p2.receipt.pk).exists())

    def test_reprint_needs_its_own_permission(self):
        _, p = self.order_with_payment()
        self.give(self.staff, "receipts.view", "receipts.issue", "records.view_all")
        self.client.force_login(self.staff)
        self.client.post(reverse("receipt_print", args=[p.receipt.pk]))
        again = self.client.post(reverse("receipt_print", args=[p.receipt.pk]), follow=True)
        self.assertContains(again, "not allowed")
        self.assertEqual(PrintLog.objects.count(), 1)

    def test_voided_payment_voids_the_receipt_and_blocks_printing(self):
        _, p = self.order_with_payment()
        self.client.force_login(self.admin)
        self.client.post(reverse("payment_void", args=[p.pk]), {"reason": "wrong amount"})
        p.refresh_from_db()
        self.assertTrue(p.receipt.is_void)
        r = self.client.post(reverse("receipt_print", args=[p.receipt.pk]), follow=True)
        self.assertContains(r, "void")
        self.assertEqual(PrintLog.objects.count(), 0)
        self.assertContains(self.client.get(reverse("receipt_list")), p.receipt.number)

    def test_balance_after_is_shown(self):
        o = self.place(pay_amount="300", lines=((None, 100, "10.00"),))  # total 1000
        self.client.force_login(self.admin)
        r = self.client.get(reverse("receipt_detail", args=[o.payments.get().receipt.pk]))
        self.assertContains(r, "700.00")

    def test_staff_cannot_open_someone_elses_receipt(self):
        _, p = self.order_with_payment()
        self.give(self.staff, "receipts.view", "receipts.issue")
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("receipt_detail", args=[p.receipt.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("receipt_print", args=[p.receipt.pk])).status_code, 404)

    def test_no_view_permission_means_403(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("receipt_list")).status_code, 403)

    def test_delivery_note_prints_with_number_and_duplicate(self):
        o = self.place(pay_amount="1000", lines=((None, 100, "10.00"),))
        self.client.force_login(self.admin)
        self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o))
        d = Delivery.objects.get()
        r1 = self.client.post(reverse("note_print", args=[d.pk]))
        self.assertContains(r1, f"DN-{d.pk:04d}")
        r2 = self.client.post(reverse("note_print", args=[d.pk]))
        self.assertContains(r2, "DUPLICATE: copy 2")

    def test_voided_delivery_has_no_note(self):
        o = self.place(kind="sale", pay_amount="1000", lines=((None, 100, "10.00"),))
        d = Delivery.objects.get()
        self.client.force_login(self.admin)
        self.client.post(reverse("delivery_void", args=[d.pk]), {"reason": "wrong order"})
        r = self.client.post(reverse("note_print", args=[d.pk]), follow=True)
        self.assertContains(r, "voided")
        self.assertEqual(PrintLog.objects.count(), 0)

    def test_order_page_shows_timeline_and_receipt_link(self):
        o, p = self.order_with_payment()
        self.client.force_login(self.admin)
        r = self.client.get(reverse("order_detail", args=[o.pk]))
        self.assertContains(r, "Timeline")
        self.assertContains(r, f"receipt {p.receipt.number}")
        self.assertContains(r, reverse("receipt_detail", args=[p.receipt.pk]))
