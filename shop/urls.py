from django.urls import path

from . import views

app_name = "shop"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("register/", views.register, name="register"),
    path("login/", views.login_page, name="login"),
    path("logout/", views.logout_page, name="logout"),
    path("collections/", views.CategoryListView.as_view(), name="collections"),
    path("collections/<str:name>/", views.ProductListView.as_view(), name="category_products"),
    path("product/<int:pk>/", views.ProductDetailView.as_view(), name="product_details"),
    path("cart/", views.cart_page, name="cart"),
    path("cart/add/", views.add_to_cart, name="addtocart"),
    path("cart/remove/<int:cid>/", views.remove_cart, name="remove_cart"),
    path("favourites/", views.favviewpage, name="favviewpage"),
    path("favourites/add/", views.fav_page, name="fav"),
    path("favourites/remove/<int:fid>/", views.remove_fav, name="remove_fav"),
    path("checkout/", views.checkout, name="checkout"),
    path("orders/", views.account_orders, name="orders"),
    path("orders/<int:pk>/", views.order_detail, name="order_detail"),
]
