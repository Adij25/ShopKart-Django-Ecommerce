from django.contrib import admin

from .models import Cart, Catagory, Favourite, Order, OrderItem, Product


@admin.register(Catagory)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "selling_price", "quantity", "status", "trending")
    list_filter = ("status", "trending", "category")
    search_fields = ("name", "vendor", "description")
    list_select_related = ("category",)
    list_per_page = 30


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("user", "product", "product_qty", "created_at")
    list_select_related = ("user", "product")
    search_fields = ("user__username", "product__name")


@admin.register(Favourite)
class FavouriteAdmin(admin.ModelAdmin):
    list_display = ("user", "product", "created_at")
    list_select_related = ("user", "product")
    search_fields = ("user__username", "product__name")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "product_name", "unit_price", "quantity")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "full_name", "total_amount", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("id", "user__username", "full_name", "phone")
    list_select_related = ("user",)
    inlines = (OrderItemInline,)
    readonly_fields = ("user", "total_amount", "payment_method", "created_at")
