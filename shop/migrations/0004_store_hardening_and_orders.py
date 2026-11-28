import django.core.validators
import django.db.models.deletion
from decimal import Decimal
from django.conf import settings
from django.db import migrations, models
import shop.models



def clean_legacy_values(apps, schema_editor):
    Product = apps.get_model("shop", "Product")
    Cart = apps.get_model("shop", "Cart")
    for product in Product.objects.all().iterator():
        changed_fields = []
        if product.quantity < 0:
            product.quantity = 0
            changed_fields.append("quantity")
        if product.original_price < 0:
            product.original_price = 0
            changed_fields.append("original_price")
        if product.selling_price < 0:
            product.selling_price = 0
            changed_fields.append("selling_price")
        if changed_fields:
            product.save(update_fields=changed_fields)
    Cart.objects.filter(product_qty__lt=1).delete()


def deduplicate_saved_items(apps, schema_editor):
    Cart = apps.get_model("shop", "Cart")
    Favourite = apps.get_model("shop", "Favourite")
    for user_id, product_id in Cart.objects.values_list("user_id", "product_id").distinct():
        items = list(Cart.objects.filter(user_id=user_id, product_id=product_id).order_by("created_at", "pk"))
        if len(items) > 1:
            keeper = items[0]
            keeper.product_qty = sum(item.product_qty for item in items)
            keeper.save(update_fields=["product_qty"])
            Cart.objects.filter(pk__in=[item.pk for item in items[1:]]).delete()
    for user_id, product_id in Favourite.objects.values_list("user_id", "product_id").distinct():
        items = list(Favourite.objects.filter(user_id=user_id, product_id=product_id).order_by("created_at", "pk"))
        if len(items) > 1:
            Favourite.objects.filter(pk__in=[item.pk for item in items[1:]]).delete()



class Migration(migrations.Migration):
    dependencies = [
        ("shop", "0003_favourite"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(clean_legacy_values, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="catagory", name="status",
            field=models.BooleanField(default=False, help_text="Unchecked: visible; checked: hidden."),
        ),
        migrations.AlterField(
            model_name="product", name="status",
            field=models.BooleanField(default=False, help_text="Unchecked: visible; checked: hidden."),
        ),
        migrations.AlterField(
            model_name="product", name="trending",
            field=models.BooleanField(default=False, help_text="Show this product in the home page trending section."),
        ),
        migrations.AlterField(
            model_name="product", name="original_price",
            field=models.DecimalField(
                decimal_places=2, max_digits=10,
                validators=[django.core.validators.MinValueValidator(Decimal("0.00"))],
            ),
        ),
        migrations.AlterField(
            model_name="product", name="selling_price",
            field=models.DecimalField(
                decimal_places=2, max_digits=10,
                validators=[django.core.validators.MinValueValidator(Decimal("0.00"))],
            ),
        ),
        migrations.AlterField(
            model_name="product", name="quantity",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AlterField(
            model_name="cart", name="product_qty",
            field=models.PositiveIntegerField(
                validators=[django.core.validators.MinValueValidator(1)],
            ),
        ),
        migrations.AlterField(
            model_name="catagory", name="image",
            field=models.ImageField(blank=True, null=True, upload_to=shop.models.get_file_name, validators=[shop.models.validate_image_size]),
        ),
        migrations.AlterField(
            model_name="product", name="product_image",
            field=models.ImageField(blank=True, null=True, upload_to=shop.models.get_file_name, validators=[shop.models.validate_image_size]),
        ),
        migrations.AlterField(
            model_name="product", name="category",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="products", to="shop.catagory"),
        ),
        migrations.AlterField(
            model_name="cart", name="user",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="cart_items", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AlterField(
            model_name="cart", name="product",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="cart_items", to="shop.product"),
        ),
        migrations.AlterField(
            model_name="favourite", name="user",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="favourites", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AlterField(
            model_name="favourite", name="product",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="favourited_by", to="shop.product"),
        ),
        migrations.AlterModelOptions(
            name="catagory",
            options={"ordering": ("name",), "verbose_name": "Category", "verbose_name_plural": "Categories"},
        ),
        migrations.AlterModelOptions(name="product", options={"ordering": ("-created_at",)}),
        migrations.AlterModelOptions(name="cart", options={"ordering": ("-created_at",)}),
        migrations.AlterModelOptions(name="favourite", options={"ordering": ("-created_at",)}),
        migrations.RunPython(deduplicate_saved_items, migrations.RunPython.noop),
        migrations.AddIndex(
            model_name="catagory",
            index=models.Index(fields=["status", "name"], name="shop_cat_status_3e6f21_idx"),
        ),
        migrations.AddIndex(
            model_name="product",
            index=models.Index(fields=["status", "trending"], name="shop_prod_status_52b66a_idx"),
        ),
        migrations.AddIndex(
            model_name="product",
            index=models.Index(fields=["category", "status"], name="shop_prod_categor_ebcd21_idx"),
        ),
        migrations.AddIndex(
            model_name="product",
            index=models.Index(fields=["name"], name="shop_prod_name_7d8d1c_idx"),
        ),
        migrations.AddConstraint(
            model_name="product",
            constraint=models.CheckConstraint(check=models.Q(quantity__gte=0), name="product_quantity_nonnegative"),
        ),
        migrations.AddConstraint(
            model_name="product",
            constraint=models.CheckConstraint(check=models.Q(original_price__gte=0), name="product_original_price_nonnegative"),
        ),
        migrations.AddConstraint(
            model_name="product",
            constraint=models.CheckConstraint(check=models.Q(selling_price__gte=0), name="product_selling_price_nonnegative"),
        ),
        migrations.AddConstraint(
            model_name="cart",
            constraint=models.UniqueConstraint(fields=("user", "product"), name="unique_user_cart_product"),
        ),
        migrations.AddConstraint(
            model_name="cart",
            constraint=models.CheckConstraint(check=models.Q(product_qty__gte=1), name="cart_quantity_positive"),
        ),
        migrations.AddIndex(
            model_name="cart",
            index=models.Index(fields=["user", "created_at"], name="shop_cart_user_id_1f4a67_idx"),
        ),
        migrations.AddConstraint(
            model_name="favourite",
            constraint=models.UniqueConstraint(fields=("user", "product"), name="unique_user_favourite_product"),
        ),
        migrations.AddIndex(
            model_name="favourite",
            index=models.Index(fields=["user", "created_at"], name="shop_favou_user_id_6d2ab1_idx"),
        ),
        migrations.CreateModel(
            name="Order",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("full_name", models.CharField(max_length=150)),
                ("phone", models.CharField(max_length=20)),
                ("address", models.TextField(max_length=500)),
                ("city", models.CharField(max_length=100)),
                ("postal_code", models.CharField(max_length=12)),
                ("notes", models.CharField(blank=True, max_length=500)),
                ("total_amount", models.DecimalField(decimal_places=2, max_digits=12)),
                ("status", models.CharField(choices=[("placed", "Placed"), ("processing", "Processing"), ("shipped", "Shipped"), ("delivered", "Delivered"), ("cancelled", "Cancelled")], default="placed", max_length=20)),
                ("payment_method", models.CharField(default="Cash on delivery", max_length=30)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="orders", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ("-created_at",)},
        ),
        migrations.AddIndex(
            model_name="order",
            index=models.Index(fields=["user", "created_at"], name="shop_order_user_id_90e7a2_idx"),
        ),
        migrations.CreateModel(
            name="OrderItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("product_name", models.CharField(max_length=150)),
                ("unit_price", models.DecimalField(decimal_places=2, max_digits=10)),
                ("quantity", models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(1)])),
                ("order", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="shop.order")),
                ("product", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="order_items", to="shop.product")),
            ],
        ),
    ]
