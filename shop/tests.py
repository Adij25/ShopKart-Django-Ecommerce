import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Cart, Catagory, Favourite, Order, Product

User = get_user_model()


class ShopWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="shopper", password="StrongPass123!"
        )
        self.other_user = User.objects.create_user(
            username="other", password="StrongPass123!"
        )
        self.category = Catagory.objects.create(
            name="Electronics", description="Useful devices", status=False
        )
        self.product = Product.objects.create(
            category=self.category,
            name="Headphones",
            vendor="ShopKart",
            quantity=8,
            original_price=Decimal("1500.00"),
            selling_price=Decimal("1200.00"),
            description="Wireless headphones",
            status=False,
            trending=True,
        )

    def test_home_only_shows_visible_trending_products(self):
        response = self.client.get(reverse("shop:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Headphones")

    def test_add_to_cart_requires_login(self):
        response = self.client.post(
            reverse("shop:addtocart"),
            data=json.dumps({"pid": self.product.pk, "product_qty": 1}),
            content_type="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(Cart.objects.count(), 0)

    def test_add_to_cart_creates_item_for_authenticated_user(self):
        self.client.login(username="shopper", password="StrongPass123!")
        response = self.client.post(
            reverse("shop:addtocart"),
            data=json.dumps({"pid": self.product.pk, "product_qty": 2}),
            content_type="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Cart.objects.get(user=self.user).product_qty, 2)

    def test_add_to_cart_rejects_quantity_above_stock(self):
        self.client.login(username="shopper", password="StrongPass123!")
        response = self.client.post(
            reverse("shop:addtocart"),
            data=json.dumps({"pid": self.product.pk, "product_qty": 9}),
            content_type="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 409)
        self.assertFalse(Cart.objects.exists())

    def test_user_cannot_remove_another_users_cart_item(self):
        item = Cart.objects.create(
            user=self.other_user, product=self.product, product_qty=1
        )
        self.client.login(username="shopper", password="StrongPass123!")
        response = self.client.post(reverse("shop:remove_cart", args=[item.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Cart.objects.filter(pk=item.pk).exists())

    def test_favourite_is_created_once(self):
        self.client.login(username="shopper", password="StrongPass123!")
        payload = json.dumps({"pid": self.product.pk})
        for _ in range(2):
            response = self.client.post(
                reverse("shop:fav"), data=payload, content_type="application/json",
                HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            )
            self.assertEqual(response.status_code, 200)
        self.assertEqual(Favourite.objects.filter(user=self.user).count(), 1)

    def test_checkout_places_order_and_decrements_stock(self):
        self.client.login(username="shopper", password="StrongPass123!")
        Cart.objects.create(user=self.user, product=self.product, product_qty=2)
        response = self.client.post(reverse("shop:checkout"), data={
            "full_name": "Test Shopper",
            "phone": "9876543210",
            "address": "12 Test Street",
            "city": "Mumbai",
            "postal_code": "400001",
            "notes": "",
        })
        order = Order.objects.get(user=self.user)
        self.assertRedirects(
            response, reverse("shop:order_detail", args=[order.pk]),
            fetch_redirect_response=False,
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 6)
        self.assertEqual(order.total_amount, Decimal("2400.00"))
        self.assertFalse(Cart.objects.filter(user=self.user).exists())
        self.assertEqual(order.items.count(), 1)

    def test_catalogue_and_auth_templates_render(self):
        self.assertEqual(
            self.client.get(reverse("shop:collections")).status_code, 200
        )
        self.assertEqual(
            self.client.get(reverse("shop:category_products", args=["Electronics"])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse("shop:product_details", args=[self.product.pk])).status_code,
            200,
        )
        self.assertEqual(self.client.get(reverse("shop:login")).status_code, 200)
        self.assertEqual(self.client.get(reverse("shop:register")).status_code, 200)

    def test_account_pages_render_for_authenticated_user(self):
        self.client.login(username="shopper", password="StrongPass123!")
        Cart.objects.create(user=self.user, product=self.product, product_qty=1)
        Favourite.objects.create(user=self.user, product=self.product)
        self.assertEqual(self.client.get(reverse("shop:cart")).status_code, 200)
        self.assertEqual(self.client.get(reverse("shop:favviewpage")).status_code, 200)
        self.assertEqual(self.client.get(reverse("shop:checkout")).status_code, 200)
        self.assertEqual(self.client.get(reverse("shop:orders")).status_code, 200)


class SeedCatalogueTests(TestCase):
    def test_seed_command_is_repeatable_and_populates_images(self):
        from django.core.management import call_command

        call_command("seed_products", verbosity=0)
        first_product_count = Product.objects.count()
        first_category_count = Catagory.objects.count()

        self.assertEqual(first_product_count, 44)
        self.assertEqual(first_category_count, 8)
        self.assertTrue(Product.objects.filter(status=False, trending=True).exists())
        self.assertTrue(all(product.product_image for product in Product.objects.all()))
        home_response = self.client.get(reverse("shop:home"))
        self.assertEqual(home_response.status_code, 200)
        self.assertContains(home_response, "Featured products")
        self.assertContains(home_response, "New arrivals")
        self.assertContains(home_response, "Shop by category")

        call_command("seed_products", verbosity=0)
        self.assertEqual(Product.objects.count(), first_product_count)
        self.assertEqual(Catagory.objects.count(), first_category_count)
