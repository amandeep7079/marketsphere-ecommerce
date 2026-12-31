from django.urls import path
from apps.cart.views import (
    CartApplyCouponView,
    CartDetailView,
    CartItemAddView,
    CartItemDetailView,
    CartRemoveCouponView,
    WishlistDeleteView,
    WishlistListCreateView,
)

urlpatterns = [
    path("cart/", CartDetailView.as_view(), name="cart-detail"),
    path("cart/items/", CartItemAddView.as_view(), name="cart-item-add"),
    path("cart/items/<uuid:item_id>/", CartItemDetailView.as_view(), name="cart-item-detail"),
    path("cart/apply-coupon/", CartApplyCouponView.as_view(), name="cart-apply-coupon"),
    path("cart/remove-coupon/", CartRemoveCouponView.as_view(), name="cart-remove-coupon"),
    path("wishlist/", WishlistListCreateView.as_view(), name="wishlist-list-create"),
    path("wishlist/<uuid:product_id>/", WishlistDeleteView.as_view(), name="wishlist-delete"),
]
