import os
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


def get_file_name(instance, filename):
    """Store uploaded media under a predictable, collision-resistant path."""
    extension = os.path.splitext(filename)[1].lower()
    return f"uploads/{uuid.uuid4().hex}{extension}"


def validate_image_size(image):
    if image.size > 5 * 1024 * 1024:
        raise ValidationError("Image files must be 5 MB or smaller.")


class Catagory(models.Model):
    name = models.CharField(max_length=150)
    image = models.ImageField(upload_to=get_file_name, blank=True, null=True, validators=[validate_image_size])
    description = models.TextField(max_length=500)
    status = models.BooleanField(
        default=False, help_text="Unchecked: visible; checked: hidden."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name",)
        verbose_name = "Category"
        verbose_name_plural = "Categories"
        indexes = [models.Index(fields=("status", "name"), name="shop_cat_status_3e6f21_idx")]

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Catagory, on_delete=models.CASCADE, related_name="products"
    )
    name = models.CharField(max_length=150)
    vendor = models.CharField(max_length=150)
    product_image = models.ImageField(
        upload_to=get_file_name, blank=True, null=True,
        validators=[validate_image_size],
    )
    quantity = models.PositiveIntegerField(default=0)
    original_price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.00"))]
    )
    selling_price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.00"))]
    )
    description = models.TextField(max_length=500)
    status = models.BooleanField(
        default=False, help_text="Unchecked: visible; checked: hidden."
    )
    trending = models.BooleanField(default=False, help_text="Show this product in the home page trending section.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("status", "trending"), name="shop_prod_status_52b66a_idx"),
            models.Index(fields=("category", "status"), name="shop_prod_categor_ebcd21_idx"),
            models.Index(fields=("name",), name="shop_prod_name_7d8d1c_idx"),
        ]
        constraints = [
            models.CheckConstraint(check=Q(quantity__gte=0), name="product_quantity_nonnegative"),
            models.CheckConstraint(check=Q(original_price__gte=0), name="product_original_price_nonnegative"),
            models.CheckConstraint(check=Q(selling_price__gte=0), name="product_selling_price_nonnegative"),
        ]

    def __str__(self):
        return self.name

    @property
    def is_in_stock(self):
        return self.quantity > 0


class Cart(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cart_items"
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="cart_items"
    )
    product_qty = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(fields=("user", "product"), name="unique_user_cart_product"),
            models.CheckConstraint(check=Q(product_qty__gte=1), name="cart_quantity_positive"),
        ]
        indexes = [models.Index(fields=("user", "created_at"), name="shop_cart_user_id_1f4a67_idx")]

    @property
    def total_cost(self):
        return self.product_qty * self.product.selling_price


class Favourite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favourites"
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="favourited_by"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(fields=("user", "product"), name="unique_user_favourite_product")
        ]
        indexes = [models.Index(fields=("user", "created_at"), name="shop_favou_user_id_6d2ab1_idx")]

    def __str__(self):
        return f"{self.user} — {self.product}"


class Order(models.Model):
    class Status(models.TextChoices):
        PLACED = "placed", "Placed"
        PROCESSING = "processing", "Processing"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders"
    )
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    address = models.TextField(max_length=500)
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=12)
    notes = models.CharField(max_length=500, blank=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PLACED
    )
    payment_method = models.CharField(max_length=30, default="Cash on delivery")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("user", "created_at"), name="shop_order_user_id_90e7a2_idx")]

    def __str__(self):
        return f"Order #{self.pk}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name="items"
    )
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="order_items"
    )
    product_name = models.CharField(max_length=150)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    @property
    def line_total(self):
        return self.unit_price * self.quantity


# Keep historical migration references importable.
getFileName = get_file_name
