import json
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import DetailView, ListView

from .forms import CheckoutForm, CustomUserForm, LoginForm
from .models import Cart, Catagory, Favourite, Order, OrderItem, Product


class HomeView(ListView):
    model = Product
    template_name = "shop/index.html"
    context_object_name = "products"

    def get_queryset(self):
        return (
            Product.objects.filter(status=False, trending=True, category__status=False)
            .select_related("category")
            .only("id", "name", "product_image", "original_price", "selling_price",
                  "category__name", "trending", "quantity")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Catagory.objects.filter(status=False).only(
            "id", "name", "image", "description"
        )
        context["new_arrivals"] = (
            Product.objects.filter(status=False, category__status=False)
            .exclude(trending=True)
            .select_related("category")
            .only("id", "name", "product_image", "original_price", "selling_price",
                  "category__name", "trending", "quantity")[:8]
        )
        return context


class CategoryListView(ListView):
    model = Catagory
    template_name = "shop/collections.html"
    context_object_name = "catagory"
    queryset = Catagory.objects.filter(status=False).only(
        "id", "name", "image", "description"
    )


class ProductListView(ListView):
    model = Product
    template_name = "shop/products/index.html"
    context_object_name = "products"

    def dispatch(self, request, *args, **kwargs):
        self.category = get_object_or_404(
            Catagory, name=kwargs["name"], status=False
        )
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        queryset = Product.objects.filter(
            category=self.category, status=False
        ).select_related("category")
        query = self.request.GET.get("q", "").strip()
        if query:
            queryset = queryset.filter(
                Q(name__icontains=query) | Q(description__icontains=query)
                | Q(vendor__icontains=query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["category_name"] = self.category.name
        context["search_query"] = self.request.GET.get("q", "").strip()
        return context


class ProductDetailView(DetailView):
    model = Product
    template_name = "shop/products/product_details.html"
    context_object_name = "products"

    def get_queryset(self):
        return Product.objects.filter(
            status=False, category__status=False
        ).select_related("category")


def _json_payload(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
        return payload if isinstance(payload, dict) else None
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def _ajax_error(message, status=400):
    return JsonResponse({"status": message}, status=status)


def fav_page(request):
    if request.method != "POST" or request.headers.get("x-requested-with") != "XMLHttpRequest":
        return _ajax_error("Invalid request.", 400)
    if not request.user.is_authenticated:
        return _ajax_error("Please log in to save favourites.", 401)
    data = _json_payload(request)
    if not data or not str(data.get("pid", "")).isdigit():
        return _ajax_error("Invalid product.", 400)
    product = Product.objects.filter(
        pk=data["pid"], status=False, category__status=False
    ).first()
    if product is None:
        return _ajax_error("Product not found or unavailable.", 404)
    _, created = Favourite.objects.get_or_create(user=request.user, product=product)
    return JsonResponse({
        "status": "Product added to favourites." if created
        else "Product is already in favourites."
    }, status=200)


def add_to_cart(request):
    if request.method != "POST" or request.headers.get("x-requested-with") != "XMLHttpRequest":
        return _ajax_error("Invalid request.", 400)
    if not request.user.is_authenticated:
        return _ajax_error("Please log in to add items to your cart.", 401)
    data = _json_payload(request)
    if not data or not str(data.get("pid", "")).isdigit():
        return _ajax_error("Invalid product.", 400)
    try:
        quantity = int(data.get("product_qty", 0))
    except (TypeError, ValueError):
        return _ajax_error("Enter a valid quantity.", 400)
    if not 1 <= quantity <= 10:
        return _ajax_error("Quantity must be between 1 and 10.", 400)

    try:
        with transaction.atomic():
            product = Product.objects.select_for_update().get(
                pk=data["pid"], status=False, category__status=False
            )
            if product.quantity < quantity:
                return _ajax_error("Requested quantity is not available in stock.", 409)

            cart_item, created = Cart.objects.get_or_create(
                user=request.user, product=product,
                defaults={"product_qty": quantity},
            )
            if not created:
                new_quantity = cart_item.product_qty + quantity
                if new_quantity > min(product.quantity, 10):
                    return _ajax_error("The cart quantity exceeds available stock.", 409)
                cart_item.product_qty = new_quantity
                cart_item.save(update_fields=("product_qty",))
    except Product.DoesNotExist:
        return _ajax_error("Product not found or unavailable.", 404)
    except IntegrityError:
        return _ajax_error("Unable to update your cart. Please try again.", 409)

    return JsonResponse({
        "status": "Product added to cart." if created
        else "Cart quantity updated."
    })


@login_required
def cart_page(request):
    cart = (
        Cart.objects.filter(user=request.user)
        .select_related("product", "product__category")
    )
    total = sum((item.total_cost for item in cart), Decimal("0.00"))
    return render(request, "shop/cart.html", {"cart": cart, "total": total})


@login_required
def remove_cart(request, cid):
    if request.method != "POST":
        return _ajax_error("Use the remove button to update your cart.", 405)
    item = get_object_or_404(Cart, pk=cid, user=request.user)
    item.delete()
    messages.success(request, "Item removed from your cart.")
    return redirect("shop:cart")


@login_required
def favviewpage(request):
    fav = (
        Favourite.objects.filter(user=request.user)
        .select_related("product", "product__category")
    )
    return render(request, "shop/fav.html", {"fav": fav})


@login_required
def remove_fav(request, fid):
    if request.method != "POST":
        return _ajax_error("Use the remove button to update your favourites.", 405)
    item = get_object_or_404(Favourite, pk=fid, user=request.user)
    item.delete()
    messages.success(request, "Item removed from your favourites.")
    return redirect("shop:favviewpage")


def login_page(request):
    if request.user.is_authenticated:
        return redirect("shop:home")
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password"],
        )
        if user is not None:
            login(request, user)
            messages.success(request, "Welcome back!")
            next_url = request.POST.get("next") or request.GET.get("next")
            from django.utils.http import url_has_allowed_host_and_scheme
            if next_url and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect("shop:home")
        form.add_error(None, "Invalid username or password.")
    return render(request, "shop/login.html", {"form": form})


def register(request):
    if request.user.is_authenticated:
        return redirect("shop:home")
    form = CustomUserForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Registration successful. You can log in now.")
        return redirect("shop:login")
    return render(request, "shop/register.html", {"form": form})


@login_required
def logout_page(request):
    if request.method != "POST":
        return _ajax_error("Invalid request method.", 405)
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("shop:home")


@login_required
def checkout(request):
    cart_items = list(
        Cart.objects.filter(user=request.user).select_related("product")
    )
    if not cart_items:
        messages.info(request, "Your cart is empty.")
        return redirect("shop:cart")

    form = CheckoutForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                locked_items = list(
                    Cart.objects.select_for_update()
                    .filter(user=request.user)
                    .select_related("product")
                )
                if not locked_items:
                    messages.info(request, "Your cart is empty.")
                    return redirect("shop:cart")

                locked_products = {}
                for item in locked_items:
                    product = Product.objects.select_for_update().get(pk=item.product_id)
                    if product.status or product.category.status or product.quantity < item.product_qty:
                        raise ValueError(
                            f"Insufficient stock for {product.name}. Please update your cart."
                        )
                    locked_products[product.pk] = product

                total = sum(
                    (locked_products[item.product_id].selling_price * item.product_qty
                     for item in locked_items),
                    Decimal("0.00"),
                )
                order = form.save(commit=False)
                order.user = request.user
                order.total_amount = total
                order.payment_method = "Cash on delivery"
                order.save()

                for item in locked_items:
                    product = locked_products[item.product_id]
                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        product_name=product.name,
                        unit_price=product.selling_price,
                        quantity=item.product_qty,
                    )
                    product.quantity -= item.product_qty
                    product.save(update_fields=("quantity",))
                Cart.objects.filter(user=request.user).delete()
        except ValueError as error:
            messages.error(request, str(error))
            return redirect("shop:cart")

        messages.success(request, f"Your order #{order.pk} has been placed.")
        return redirect("shop:order_detail", pk=order.pk)

    total = sum((item.total_cost for item in cart_items), Decimal("0.00"))
    return render(request, "shop/checkout.html", {
        "form": form, "cart": cart_items, "total": total,
    })


@login_required
def order_detail(request, pk):
    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        pk=pk, user=request.user,
    )
    return render(request, "shop/order_detail.html", {"order": order})


@login_required
def account_orders(request):
    orders = Order.objects.filter(user=request.user).prefetch_related("items")
    return render(request, "shop/orders.html", {"orders": orders})
