from django.test import TestCase
from django.urls import reverse

from apps.accounts import services as acc
from apps.accounts.models import User
from apps.audit.models import AuditLog

from .models import Customer, ExpenseCategory, Machine, Product, Vehicle
from .registry import MASTERS


class Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", password="Boss-pass-123")
        self.staff = User.objects.create_user("amma", password="Amma-pass-123")

    def login(self, user):
        self.client.force_login(user)

    def give(self, *codes):
        for c in codes:
            acc.grant(self.admin, self.staff, c)
        self.staff = User.objects.get(pk=self.staff.pk)


class SeedTests(TestCase):
    def test_five_block_products_cement_and_dust(self):
        blocks = set(Product.objects.filter(kind="finished").values_list("size_inches", "block_type"))
        self.assertEqual(blocks, {(4, "solid"), (5, "hollow"), (5, "solid"), (6, "hollow"), (6, "solid")})
        self.assertEqual(Product.objects.get(name="Cement").unit, "bag")
        self.assertEqual(Product.objects.get(name="Quarry dust").unit, "trip")

    def test_no_prices_invented(self):
        self.assertFalse(Product.objects.filter(selling_price__isnull=False).exists())

    def test_three_machines_and_categories(self):
        self.assertEqual(list(Machine.objects.values_list("name", flat=True)), ["Machine 1", "Machine 2", "Machine 3"])
        names = set(ExpenseCategory.objects.values_list("name", flat=True))
        self.assertIn("Electricity (prepaid)", names)
        self.assertEqual(len(names), 8)


class PermissionTests(Base):
    def test_every_list_screen_blocks_a_user_with_no_permissions(self):
        self.login(self.staff)
        for m in MASTERS:
            for name, args in (("master_list", [m.key]), ("master_add", [m.key])):
                self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 403, (m.key, name))

    def test_anonymous_is_sent_to_login(self):
        r = self.client.get(reverse("master_list", args=["product"]))
        self.assertEqual(r.status_code, 302)

    def test_unknown_list_is_404(self):
        self.login(self.admin)
        self.assertEqual(self.client.get("/lists/nonsense/").status_code, 404)

    def test_view_permission_allows_list_but_not_add_or_toggle(self):
        self.give("customers.view")
        c = Customer.objects.create(name="Kofi")
        self.login(self.staff)
        self.assertEqual(self.client.get(reverse("master_list", args=["customer"])).status_code, 200)
        self.assertEqual(self.client.get(reverse("master_add", args=["customer"])).status_code, 403)
        self.assertEqual(self.client.post(reverse("master_toggle", args=["customer", c.pk])).status_code, 403)

    def test_machines_use_manage_machines(self):
        self.give("production.view")
        self.login(self.staff)
        self.assertEqual(self.client.post(reverse("master_add", args=["machine"]), {"name": "Machine 4"}).status_code, 403)
        self.give("production.manage_machines")
        self.client.post(reverse("master_add", args=["machine"]), {"name": "Machine 4"})
        self.assertTrue(Machine.objects.filter(name="Machine 4").exists())

    def test_destination_routes_only_work_for_customers(self):
        self.login(self.admin)
        m = Machine.objects.first()
        r = self.client.post(reverse("destination_add", args=["machine", m.pk]), {"label": "x"})
        self.assertEqual(r.status_code, 404)

    def test_sidebar_only_lists_what_the_user_may_view(self):
        self.give("customers.view")
        self.login(self.staff)
        html = self.client.get(reverse("home")).content.decode()
        self.assertIn(reverse("master_list", args=["customer"]), html)
        self.assertNotIn(reverse("master_list", args=["supplier"]), html)

    def test_new_permissions_exist_and_are_grantable(self):
        for code in ("vehicles.view", "vehicles.add", "vehicles.edit", "vehicles.delete", "expenses.manage_categories"):
            acc.grant(self.admin, self.staff, code)


class ProductTests(Base):
    def setUp(self):
        super().setUp()
        self.login(self.admin)

    def post_block(self, **kw):
        data = {"name": 'Solid 7"', "kind": "finished", "size_inches": "5", "block_type": "hollow", "unit": "block",
                "selling_price": "9.50", "low_stock_level": "100"}
        data.update(kw)
        return self.client.post(reverse("master_add", args=["product"]), data)

    def test_no_hollow_4_inch(self):
        r = self.post_block(name="Hollow four", size_inches="4", block_type="hollow")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "no hollow 4")
        self.assertFalse(Product.objects.filter(name="Hollow four").exists())

    def test_duplicate_size_and_type_rejected(self):
        r = self.post_block(name="Another hollow 5")
        self.assertContains(r, "already exists")

    def test_finished_block_needs_price(self):
        Product.objects.filter(size_inches=6, block_type="solid").delete()
        r = self.post_block(name="Solid six", size_inches="6", block_type="solid", selling_price="")
        self.assertContains(r, "needs a selling price")

    def test_raw_material_ignores_size_and_price(self):
        self.client.force_login(self.admin)
        r = self.client.post("/lists/material/new/", {"name": "Water", "brand": "", "grade": "", "unit": "trip", "low_stock_level": "0", "size_inches": "5", "selling_price": "3"})
        self.assertEqual(r.status_code, 302)
        p = Product.objects.get(name="Water")
        self.assertEqual(p.kind, "raw")
        self.assertIsNone(p.size_inches)
        self.assertIsNone(p.selling_price)

    def test_name_unique_ignoring_case(self):
        self.client.force_login(self.admin)
        r = self.client.post("/lists/material/new/", {"name": "cement", "brand": "", "grade": "", "unit": "bag", "low_stock_level": "0"})
        self.assertContains(r, "already used")

    def test_set_price_is_audited_with_old_and_new(self):
        p = Product.objects.get(name='Solid 5"')
        data = {"name": p.name, "kind": "finished", "size_inches": "5", "block_type": "solid", "unit": "block",
                "selling_price": "7.25", "low_stock_level": "0"}
        self.assertEqual(self.client.post(reverse("master_edit", args=["product", p.pk]), data).status_code, 302)
        e = AuditLog.objects.get(action="product.updated")
        self.assertEqual(e.detail["selling_price"], [None, "7.25"])
        self.assertEqual(e.username, "boss")

    def test_price_field_is_locked_without_change_price_permission(self):
        p = Product.objects.get(name='Solid 5"')
        p.selling_price = "6.00"
        p.save()
        self.give("products.view", "products.edit")
        self.login(self.staff)
        data = {"name": "Solid 5 inch", "kind": "finished", "size_inches": "5", "block_type": "solid", "unit": "block",
                "selling_price": "99.00", "low_stock_level": "0"}
        self.client.post(reverse("master_edit", args=["product", p.pk]), data)
        p.refresh_from_db()
        self.assertEqual(p.name, "Solid 5 inch")
        self.assertEqual(str(p.selling_price), "6.00")

    def test_price_chart_shows_bars_for_priced_blocks_only(self):
        a, b = Product.objects.get(name='Solid 5"'), Product.objects.get(name='Hollow 6"')
        a.selling_price, b.selling_price = "5.00", "10.00"
        a.save(); b.save()
        r = self.client.get(reverse("master_list", args=["product"]))
        bars = r.context["bars"]
        self.assertEqual([x["pct"] for x in bars], [100, 50])
        self.assertEqual(len(r.context["unpriced"]), 3)


class GenericCrudTests(Base):
    def setUp(self):
        super().setUp()
        self.login(self.admin)

    def test_add_edit_deactivate_reactivate_each_simple_list(self):
        cases = {
            "customer": {"name": "Kofi Mensah", "phone": "0244", "address": "Kasoa", "notes": ""},
            "supplier": {"name": "Cement Depot", "phone": "0200", "supplies": "cement"},
            "vehicle": {"name": "Truck 1", "plate": "gt-1234-22", "notes": ""},
            "driver": {"name": "Yaw", "phone": "0277", "notes": ""},
            "machine": {"name": "Machine 4"},
            "expense_category": {"name": "Water"},
        }
        for key, data in cases.items():
            m = next(x for x in MASTERS if x.key == key)
            self.assertEqual(self.client.post(reverse("master_add", args=[key]), data).status_code, 302, key)
            obj = getattr(__import__("apps.masters.models", fromlist=["x"]), m.model).objects.get(name=data["name"])
            self.assertTrue(AuditLog.objects.filter(action=f"{key}.created", target_id=str(obj.pk)).exists(), key)
            self.client.post(reverse("master_toggle", args=[key, obj.pk]))
            obj.refresh_from_db()
            self.assertFalse(obj.is_active, key)
            self.assertTrue(AuditLog.objects.filter(action=f"{key}.deactivated").exists())
            self.client.post(reverse("master_toggle", args=[key, obj.pk]))
            obj.refresh_from_db()
            self.assertTrue(obj.is_active, key)
            self.assertTrue(AuditLog.objects.filter(action=f"{key}.reactivated").exists())

    def test_toggle_requires_post(self):
        self.assertEqual(self.client.get(reverse("master_toggle", args=["machine", Machine.objects.first().pk])).status_code, 405)

    def test_vehicle_plate_uppercased_and_unique(self):
        self.client.post(reverse("master_add", args=["vehicle"]), {"name": "T1", "plate": "gt 1", "notes": ""})
        self.assertEqual(Vehicle.objects.get().plate, "GT 1")
        r = self.client.post(reverse("master_add", args=["vehicle"]), {"name": "T2", "plate": "GT 1", "notes": ""})
        self.assertContains(r, "already exists")

    def test_inactive_hidden_until_show_all(self):
        m = Machine.objects.first()
        self.client.post(reverse("master_toggle", args=["machine", m.pk]))
        url = reverse("master_list", args=["machine"])
        self.assertNotContains(self.client.get(url), m.name + "<")
        self.assertEqual(len(self.client.get(url + "?show=all").context["rows"]), 3)

    def test_search(self):
        r = self.client.get(reverse("master_list", args=["machine"]) + "?q=2")
        self.assertEqual([x["obj"].name for x in r.context["rows"]], ["Machine 2"])

    def test_unchanged_save_writes_no_audit_row(self):
        m = Machine.objects.first()
        self.client.post(reverse("master_edit", args=["machine", m.pk]), {"name": m.name})
        self.assertFalse(AuditLog.objects.filter(action="machine.updated").exists())


class DestinationTests(Base):
    def test_add_remove_and_audit(self):
        self.login(self.admin)
        c = Customer.objects.create(name="Kofi")
        self.client.post(reverse("destination_add", args=["customer", c.pk]), {"label": "Kasoa site"})
        self.client.post(reverse("destination_add", args=["customer", c.pk]), {"label": "kasoa SITE"})
        self.assertEqual(c.destinations.count(), 1)
        self.client.post(reverse("destination_add", args=["customer", c.pk]), {"label": "  "})
        self.assertEqual(c.destinations.count(), 1)
        d = c.destinations.get()
        self.client.post(reverse("destination_remove", args=["customer", c.pk, d.pk]))
        self.assertEqual(c.destinations.count(), 0)
        self.assertTrue(AuditLog.objects.filter(action="customer.destination_added").exists())
        self.assertTrue(AuditLog.objects.filter(action="customer.destination_removed").exists())

    def test_needs_customers_edit(self):
        c = Customer.objects.create(name="Kofi")
        acc.grant(self.admin, self.staff, "customers.view")
        self.login(User.objects.get(pk=self.staff.pk))
        self.assertEqual(self.client.post(reverse("destination_add", args=["customer", c.pk]), {"label": "x"}).status_code, 403)

    def test_cannot_remove_another_customers_destination(self):
        self.login(self.admin)
        a, b = Customer.objects.create(name="A"), Customer.objects.create(name="B")
        d = b.destinations.create(label="Site")
        self.assertEqual(self.client.post(reverse("destination_remove", args=["customer", a.pk, d.pk])).status_code, 404)


class HomeTests(Base):
    def test_admin_home_has_infographics(self):
        self.login(self.admin)
        html = self.client.get(reverse("home")).content.decode()
        for needle in ("The block range", "Machines", "Recorded actions", "Build progress"):
            self.assertIn(needle, html)

    def test_staff_without_permissions_sees_a_plain_home(self):
        self.login(self.staff)
        r = self.client.get(reverse("home"))
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "Build progress")
        self.assertNotContains(r, "The block range")

    def test_no_external_resources_are_loaded(self):
        self.login(self.admin)
        html = self.client.get(reverse("home")).content.decode()
        self.assertNotIn("cdn.", html)
        self.assertNotIn("http://", html.replace("http://www.w3.org", ""))


class RawMaterialTests(TestCase):
    def setUp(self):
        from apps.accounts.models import User
        self.admin = User.objects.create_superuser("boss", password="Boss-pass-123")
        self.client.force_login(self.admin)

    def test_cement_is_counted_in_bags_with_brand_and_grade(self):
        cement = Product.objects.get(role="cement")
        self.assertEqual((cement.unit, cement.low_stock_level, cement.track_stock), ("bag", 15, True))
        r = self.client.post(f"/lists/material/{cement.pk}/", {"name": "Cement", "brand": "Dangote", "grade": "42.5R", "unit": "trip", "low_stock_level": "20"})
        self.assertEqual(r.status_code, 302)
        cement.refresh_from_db()
        self.assertEqual((cement.brand, cement.grade, cement.unit, cement.low_stock_level), ("Dangote", "42.5R", "bag", 20))  # unit stays bag
        self.assertEqual(str(cement), "Cement (Dangote 42.5R)")
        self.assertIsNone(cement.selling_price)

    def test_cement_form_has_no_size_type_or_price(self):
        html = self.client.get(f"/lists/material/{Product.objects.get(role="cement").pk}/").content.decode()
        for name in ('name="brand"', 'name="grade"'):
            self.assertIn(name, html)
        for name in ("size_inches", "block_type", "selling_price"):
            self.assertNotIn(name, html)

    def test_dust_is_not_stock_tracked_and_has_only_a_name(self):
        dust = Product.objects.get(role="quarry_dust")
        self.assertFalse(dust.track_stock)
        html = self.client.get(f"/lists/material/{dust.pk}/").content.decode()
        self.assertNotIn("low_stock_level", html)
        self.assertNotIn('name="brand"', html)

    def test_menu_has_raw_materials_under_inventory_and_products_lists_blocks_only(self):
        html = self.client.get("/").content.decode()
        self.assertIn('href="/lists/material/"', html)
        self.assertIn("Inventory", html)
        products = self.client.get("/lists/product/").content.decode()
        self.assertNotIn("Quarry dust", products)
        self.assertIn("Quarry dust", self.client.get("/lists/material/").content.decode())

    def test_blocks_cannot_be_added_through_the_raw_material_screen(self):
        self.client.post("/lists/material/new/", {"name": "Sneaky", "unit": "bag", "low_stock_level": "0"})
        self.assertEqual(Product.objects.get(name="Sneaky").kind, "raw")
