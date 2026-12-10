from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts import services as acc
from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.core.models import SiteSetting
from apps.masters.models import Product
from apps.stock import services as stock
from apps.stock.models import StockMovement

from .models import Delivery, Order, Payment


class Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password="Boss-pass-123")
        self.staff = User.objects.create_user("amma", password="Amma-pass-123")
        self.today = timezone.localdate()
        self.b5 = Product.objects.get(name='Hollow 5"')
        self.s6 = Product.objects.get(name='Solid 6"')
        for p, price in ((self.b5, "10.00"), (self.s6, "14.00")):
            p.selling_price = Decimal(price)
            p.save()
        stock.adjust(self.admin, self.b5, 1000, StockMovement.OPENING, "counted at start")
        stock.adjust(self.admin, self.s6, 500, StockMovement.OPENING, "counted at start")

    def give(self, user, *codes):
        for c in codes:
            acc.grant(self.admin, user, c)

    def level(self, product):
        return next(r for r in stock.levels() if r["product"].pk == product.pk)

    def order_data(self, lines=((None, 100, ""),), **kw):
        d = {"date": self.today.isoformat(), "customer": "", "customer_name": "Kofi Mensah", "phone": "024", "location": "East Legon site", "notes": "",
             "pay_amount": "", "pay_method": "cash", "pay_reference": "",
             "lines-TOTAL_FORMS": str(len(lines)), "lines-INITIAL_FORMS": "0", "lines-MIN_NUM_FORMS": "0", "lines-MAX_NUM_FORMS": "1000"}
        for i, (product, qty, price) in enumerate(lines):
            d[f"lines-{i}-product"] = (product or self.b5).pk
            d[f"lines-{i}-quantity"] = qty
            d[f"lines-{i}-unit_price"] = price
        d.update(kw)
        return d

    def place(self, **kw):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("order_add"), self.order_data(**kw))
        self.assertEqual(r.status_code, 302, getattr(r, "context", None) and r.context["form"].errors)
        return Order.objects.latest("id")

    def deliver_data(self, order, **qty):
        d = {"date": self.today.isoformat(), "notes": ""}
        for line in order.lines.all():
            d[f"line_{line.pk}"] = qty.get(line.product.name, line.remaining)
        return d


class OrderTests(Base):
    def test_paid_in_full_at_counter(self):
        o = self.place(pay_amount="1000")
        self.assertEqual((o.number, o.total, o.paid, o.pay_status), (f"ORD-{o.pk:04d}", Decimal("1000"), Decimal("1000"), "paid"))
        self.assertEqual(o.delivery_status, "none")
        self.assertTrue(AuditLog.objects.filter(action="order.created").exists() and AuditLog.objects.filter(action="payment.created").exists())

    def test_part_paid_and_unpaid(self):
        o = self.place(pay_amount="400")
        self.assertEqual((o.pay_status, o.balance), ("part", Decimal("600")))
        o2 = self.place()
        self.assertEqual((o2.pay_status, o2.paid), ("unpaid", Decimal("0")))
        self.assertFalse(o2.payments.exists())

    def test_placing_an_order_does_not_touch_stock(self):
        self.place(pay_amount="1000")
        self.assertEqual(self.level(self.b5)["on_hand"], 1000)

    def test_mixed_blocks_on_one_order(self):
        o = self.place(lines=((self.b5, 100, ""), (self.s6, 50, "")))
        self.assertEqual(o.total, Decimal("1700"))
        self.assertEqual(o.blocks_ordered, 150)

    def test_price_comes_from_product_without_permission(self):
        self.give(self.staff, "orders.view", "orders.add")
        self.client.force_login(self.staff)
        self.client.post(reverse("order_add"), self.order_data(lines=((self.b5, 10, "1.00"),)))
        self.assertEqual(Order.objects.get().lines.get().unit_price, Decimal("10.00"))

    def test_price_can_be_changed_with_permission(self):
        self.give(self.staff, "orders.view", "orders.add", "orders.change_price")
        self.client.force_login(self.staff)
        self.client.post(reverse("order_add"), self.order_data(lines=((self.b5, 10, "12.50"),)))
        self.assertEqual(Order.objects.get().lines.get().unit_price, Decimal("12.50"))
        self.assertEqual(Order.objects.get().total, Decimal("125.00"))

    def test_rules(self):
        self.client.force_login(self.admin)
        url = reverse("order_add")
        self.assertContains(self.client.post(url, self.order_data(customer_name="")), "Enter the customer")
        self.assertContains(self.client.post(url, self.order_data(lines=((self.b5, 0, ""),))), "Enter how many")
        self.assertContains(self.client.post(url, self.order_data(lines=((self.b5, 5, ""), (self.b5, 5, "")))), "once")
        self.assertContains(self.client.post(url, self.order_data(date=(self.today + timedelta(days=1)).isoformat())), "future")
        self.assertContains(self.client.post(url, self.order_data(pay_amount="5000")), "more than the order total")
        self.assertFalse(Order.objects.exists())
        self.assertFalse(Payment.objects.exists())

    def test_block_without_price_refused(self):
        self.b5.selling_price = None
        self.b5.save()
        self.client.force_login(self.admin)
        self.assertContains(self.client.post(reverse("order_add"), self.order_data()), "no selling price")

    def test_existing_customer_fills_blanks(self):
        from apps.masters.models import Customer
        c = Customer.objects.create(name="Ama Builders", phone="050", address="Tema")
        o = self.place(customer=c.pk, customer_name="", phone="", location="")
        self.assertEqual((o.customer_name, o.phone, o.location), ("Ama Builders", "050", "Tema"))

    def test_edit_lines_before_delivery_and_lock_after(self):
        o = self.place()
        line = o.lines.get()
        self.client.force_login(self.admin)
        data = {"date": self.today.isoformat(), "customer": "", "customer_name": "Kofi Mensah", "phone": "", "location": "Tema", "notes": "",
                "lines-TOTAL_FORMS": "1", "lines-INITIAL_FORMS": "1", "lines-MIN_NUM_FORMS": "0", "lines-MAX_NUM_FORMS": "1000",
                "lines-0-id": line.pk, "lines-0-order": o.pk, "lines-0-product": self.b5.pk, "lines-0-quantity": "120", "lines-0-unit_price": ""}
        self.assertEqual(self.client.post(reverse("order_edit", args=[o.pk]), data).status_code, 302)
        o = Order.objects.get(pk=o.pk)
        self.assertEqual((o.blocks_ordered, o.total, o.location), (120, Decimal("1200"), "Tema"))
        self.assertTrue(AuditLog.objects.filter(action="order.updated").exists())
        self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o, **{'Hollow 5"': 20}))
        r = self.client.get(reverse("order_edit", args=[o.pk]))
        self.assertContains(r, "lines are locked")

    def test_cannot_cut_total_below_paid(self):
        o = self.place(pay_amount="1000")
        line = o.lines.get()
        self.client.force_login(self.admin)
        data = {"date": self.today.isoformat(), "customer": "", "customer_name": "Kofi Mensah", "phone": "", "location": "", "notes": "",
                "lines-TOTAL_FORMS": "1", "lines-INITIAL_FORMS": "1", "lines-MIN_NUM_FORMS": "0", "lines-MAX_NUM_FORMS": "1000",
                "lines-0-id": line.pk, "lines-0-order": o.pk, "lines-0-product": self.b5.pk, "lines-0-quantity": "50", "lines-0-unit_price": ""}
        self.client.post(reverse("order_edit", args=[o.pk]), data)
        self.assertEqual(Order.objects.get(pk=o.pk).blocks_ordered, 100)


class PaymentTests(Base):
    def test_pay_in_parts_then_overpay_refused(self):
        o = self.place()
        for amount in ("300", "700"):
            self.client.post(reverse("order_pay", args=[o.pk]), {"date": self.today.isoformat(), "amount": amount, "method": "momo", "reference": "TX1"})
        o = Order.objects.get(pk=o.pk)
        self.assertEqual((o.pay_status, o.paid), ("paid", Decimal("1000")))
        r = self.client.post(reverse("order_pay", args=[self.place().pk]), {"date": self.today.isoformat(), "amount": "250", "method": "cash", "reference": ""}, follow=True)
        self.assertContains(r, "750.00 still to pay")
        self.client.post(reverse("order_pay", args=[o.pk]), {"date": self.today.isoformat(), "amount": "1", "method": "cash", "reference": ""})
        self.assertEqual(o.payments.count(), 2)

    def test_void_payment_reopens_balance(self):
        o = self.place(pay_amount="1000")
        p = o.payments.get()
        self.client.post(reverse("payment_void", args=[p.pk]), {"reason": "typed twice"})
        o = Order.objects.get(pk=o.pk)
        self.assertEqual((o.paid, o.pay_status), (Decimal("0"), "unpaid"))
        self.assertTrue(o.payments.get().is_void)
        self.assertTrue(AuditLog.objects.filter(action="payment.voided").exists())
        self.client.post(reverse("payment_void", args=[p.pk]), {"reason": "again"})  # already void: no error, no change

    def test_void_needs_reason(self):
        o = self.place(pay_amount="1000")
        self.client.post(reverse("payment_void", args=[o.payments.get().pk]), {"reason": ""})
        self.assertFalse(o.payments.get().is_void)

    def test_payment_needs_permission(self):
        o = self.place()
        self.give(self.staff, "orders.view", "records.view_all")
        self.client.force_login(self.staff)
        r = self.client.post(reverse("order_pay", args=[o.pk]), {"date": self.today.isoformat(), "amount": "10", "method": "cash", "reference": ""})
        self.assertEqual(r.status_code, 403)


class DeliveryTests(Base):
    def test_delivery_takes_blocks_out_of_stock(self):
        o = self.place(pay_amount="1000")
        self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o))
        d = Delivery.objects.get()
        self.assertEqual((d.blocks, d.payout), (100, Decimal("40.00")))  # 100 x the default rate of 0.40
        self.assertEqual(self.level(self.b5)["on_hand"], 900)
        o = Order.objects.get(pk=o.pk)
        self.assertEqual((o.delivery_status, o.blocks_left), ("done", 0))

    def test_deliver_in_several_trips(self):
        o = self.place(pay_amount="1000")
        url = reverse("order_deliver", args=[o.pk])
        self.client.post(url, self.deliver_data(o, **{'Hollow 5"': 30}))
        self.assertEqual(Order.objects.get(pk=o.pk).delivery_status, "part")
        self.client.post(url, self.deliver_data(o, **{'Hollow 5"': 70}))
        self.assertEqual((Order.objects.get(pk=o.pk).delivery_status, Delivery.objects.count()), ("done", 2))
        self.assertEqual(self.level(self.b5)["on_hand"], 900)

    def test_cannot_deliver_more_than_ordered(self):
        o = self.place(pay_amount="1000")
        r = self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o, **{'Hollow 5"': 101}))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Delivery.objects.exists())
        self.assertEqual(self.level(self.b5)["on_hand"], 1000)

    def test_empty_delivery_refused(self):
        o = self.place(pay_amount="1000")
        r = self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o, **{'Hollow 5"': 0}))
        self.assertContains(r, "at least one line")

    def test_delivery_before_order_date_or_in_future_refused(self):
        o = self.place(pay_amount="1000")
        url = reverse("order_deliver", args=[o.pk])
        d = self.deliver_data(o)
        d["date"] = (self.today + timedelta(days=1)).isoformat()
        self.assertContains(self.client.post(url, d), "future")
        d["date"] = (self.today - timedelta(days=3)).isoformat()
        self.assertContains(self.client.post(url, d), "before the order date")

    def test_delivery_on_credit_needs_permission(self):
        o = self.place()  # nothing paid
        self.give(self.staff, "orders.view", "deliveries.view", "deliveries.add", "records.view_all")
        self.client.force_login(self.staff)
        r = self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o))
        self.assertContains(r, "still owes")
        self.assertFalse(Delivery.objects.exists())
        self.give(self.staff, "orders.approve_credit")
        r = self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o), follow=True)
        self.assertContains(r, "Delivered on credit")
        self.assertEqual(Delivery.objects.count(), 1)

    def test_admin_can_deliver_on_credit(self):
        o = self.place()
        r = self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o), follow=True)
        self.assertContains(r, "Delivered on credit")

    def test_below_zero_warns_but_saves(self):
        o = self.place(lines=((self.b5, 1500, ""),), pay_amount="15000")
        r = self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o), follow=True)
        self.assertContains(r, "below zero")
        self.assertEqual(self.level(self.b5)["on_hand"], -500)

    def test_void_delivery_puts_blocks_back(self):
        o = self.place(pay_amount="1000")
        self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o))
        d = Delivery.objects.get()
        self.client.post(reverse("delivery_void", args=[d.pk]), {"reason": "never left"})
        self.assertEqual(self.level(self.b5)["on_hand"], 1000)
        o = Order.objects.get(pk=o.pk)
        self.assertEqual((o.delivery_status, o.blocks_left), ("none", 100))
        self.assertTrue(AuditLog.objects.filter(action="delivery.voided").exists())

    def test_loader_payout_uses_setting(self):
        SiteSetting.objects.create(key="delivery_payout_rate", value="0.50")
        o = self.place(pay_amount="1000")
        self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o))
        self.assertEqual(Delivery.objects.get().payout, Decimal("50.00"))

    def test_deliveries_permission(self):
        o = self.place(pay_amount="1000")
        self.give(self.staff, "orders.view", "deliveries.view", "records.view_all")
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o)).status_code, 403)


class CancelTests(Base):
    def test_cancel_needs_payments_and_deliveries_voided_first(self):
        o = self.place(pay_amount="1000")
        self.client.post(reverse("order_cancel", args=[o.pk]), {"reason": "changed mind"})
        self.assertFalse(Order.objects.get(pk=o.pk).is_void)
        self.client.post(reverse("payment_void", args=[o.payments.get().pk]), {"reason": "refunded"})
        self.client.post(reverse("order_cancel", args=[o.pk]), {"reason": "changed mind"})
        o = Order.objects.get(pk=o.pk)
        self.assertTrue(o.is_void)
        self.assertEqual(o.pay_status, "cancelled")
        self.assertTrue(AuditLog.objects.filter(action="order.cancelled").exists())

    def test_cancelled_order_cannot_be_delivered(self):
        o = self.place()
        self.client.post(reverse("order_cancel", args=[o.pk]), {"reason": "mistake"})
        r = self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o), follow=True)
        self.assertFalse(Delivery.objects.exists())
        self.assertContains(r, "Nothing is left to deliver")


class VisibilityAndScreens(Base):
    def test_own_orders_only_without_view_all(self):
        mine = self.place()
        self.give(self.staff, "orders.view", "orders.add", "deliveries.view")
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("order_detail", args=[mine.pk])).status_code, 404)
        self.client.post(reverse("order_add"), self.order_data())
        self.assertEqual(Order.objects.filter(created_by=self.staff).count(), 1)
        self.assertNotContains(self.client.get(reverse("order_list")), f'href="/orders/{mine.pk}/"')
        self.give(self.staff, "records.view_all")
        self.assertEqual(self.client.get(reverse("order_detail", args=[mine.pk])).status_code, 200)

    def test_screens_render(self):
        o = self.place(pay_amount="400")
        self.client.post(reverse("order_deliver", args=[o.pk]), self.deliver_data(o, **{'Hollow 5"': 40}))
        d = Delivery.objects.get()
        for name, args in (("order_list", []), ("order_add", []), ("order_detail", [o.pk]), ("order_edit", [o.pk]), ("order_deliver", [o.pk]),
                           ("delivery_list", []), ("delivery_pick", []), ("delivery_detail", [d.pk])):
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200, name)
        self.assertContains(self.client.get(reverse("order_list")), "Still owed")
        self.assertContains(self.client.get(reverse("delivery_pick")), o.number)

    def test_csv_export_needs_permission_and_is_safe(self):
        o = self.place(customer_name="=cmd()")
        r = self.client.get(reverse("order_list") + "?export=csv")
        self.assertIn("'=cmd()", r.content.decode())
        self.give(self.staff, "orders.view", "records.view_all")
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("order_list") + "?export=csv").status_code, 403)

    def test_menu_has_orders_and_deliveries_but_not_machines_vehicles_drivers(self):
        self.client.force_login(self.admin)
        html = self.client.get(reverse("home")).content.decode()
        for url in ("/orders/", "/deliveries/"):
            self.assertIn(f'href="{url}"', html)
        for url in ("/lists/machine/", "/lists/vehicle/", "/lists/driver/", "/production/downtime/"):
            self.assertNotIn(f'<a class="nav" href="{url}"', html)
        self.assertEqual(self.client.get("/lists/machine/").status_code, 200)  # still reachable by address

    def test_products_list_is_blocks_only_with_raw_materials_apart(self):
        self.client.force_login(self.admin)
        blocks = self.client.get("/lists/product/").content.decode()
        self.assertIn("Hollow 5", blocks)
        self.assertNotIn(">Cement<", blocks)
        raw = self.client.get("/lists/material/").content.decode()
        self.assertIn("Cement", raw)
        self.assertNotIn("Hollow 5", raw.split("<tbody>")[1])


class SaleTests(Base):
    """A sale is an order that is delivered at once."""

    def sale(self, **kw):
        self.client.force_login(self.admin)
        return self.client.post(reverse("order_add"), self.order_data(kind="sale", **kw), follow=True)

    def test_sale_paid_in_full_delivers_and_takes_stock(self):
        r = self.sale(pay_amount="1000")
        o = Order.objects.get()
        self.assertEqual((o.kind, o.number, o.pay_status, o.delivery_status), ("sale", f"SAL-{o.pk:04d}", "paid", "done"))
        self.assertEqual(self.level(self.b5)["on_hand"], 900)
        self.assertEqual(Delivery.objects.get().blocks, 100)
        self.assertContains(r, "paid in full")

    def test_sale_with_nothing_paid_is_a_credit_sale_for_admin(self):
        r = self.sale()
        self.assertContains(r, "Delivered on credit")
        self.assertEqual(Order.objects.get().delivery_status, "done")

    def test_sale_unpaid_refused_without_credit_permission_and_nothing_saved(self):
        self.give(self.staff, "orders.view", "orders.add", "deliveries.add", "payments.add")
        self.client.force_login(self.staff)
        r = self.client.post(reverse("order_add"), self.order_data(kind="sale"), follow=True)
        self.assertContains(r, "still owes")
        self.assertFalse(Order.objects.exists())
        self.assertEqual(self.level(self.b5)["on_hand"], 1000)

    def test_sale_option_needs_the_deliveries_permission(self):
        self.give(self.staff, "orders.view", "orders.add")
        self.client.force_login(self.staff)
        self.assertNotContains(self.client.get(reverse("order_add")), "Save as")
        self.client.post(reverse("order_add"), self.order_data(kind="sale"))
        self.assertEqual(Order.objects.get().kind, "order")  # asked for a sale, got an order: no delivery happened
        self.assertFalse(Delivery.objects.exists())

    def test_default_is_an_order_and_list_filters_by_type(self):
        self.place()
        self.sale(pay_amount="1000")
        self.assertEqual(sorted(Order.objects.values_list("kind", flat=True)), ["order", "sale"])
        self.client.force_login(self.admin)
        html = self.client.get(reverse("order_list") + "?kind=sale").content.decode()
        self.assertIn("SAL-", html)
        self.assertNotIn("ORD-0001", html)

    def test_cancelling_a_sale_needs_its_delivery_and_payment_voided_first(self):
        self.sale(pay_amount="1000")
        o = Order.objects.get()
        self.client.post(reverse("order_cancel", args=[o.pk]), {"reason": "mistake"})
        self.assertFalse(Order.objects.get().is_void)
        self.client.post(reverse("delivery_void", args=[Delivery.objects.get().pk]), {"reason": "mistake"})
        self.client.post(reverse("payment_void", args=[o.payments.get().pk]), {"reason": "mistake"})
        self.client.post(reverse("order_cancel", args=[o.pk]), {"reason": "mistake"})
        self.assertTrue(Order.objects.get().is_void)
        self.assertEqual(self.level(self.b5)["on_hand"], 1000)
