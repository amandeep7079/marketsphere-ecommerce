from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cart.models import Cart, CartItem, WishlistItem
from apps.cart.serializers import AddCartItemSerializer, ApplyCouponSerializer, UpdateCartItemSerializer
from apps.cart.services import calculate_cart_summary, validate_coupon_for_cart
from apps.catalog.models import Product, ProductVariant
from apps.catalog.serializers import PublicProductListSerializer
from apps.promotions.models import Coupon
from apps.users.permissions import IsCustomer


def _get_or_create_customer_cart(user) -> Cart:
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


class CartDetailView(APIView):
    """Retrieve persistent shopping cart with server-calculated totals."""

    permission_classes = [IsCustomer]

    def get(self, request):
        cart = _get_or_create_customer_cart(request.user)
        return Response(calculate_cart_summary(cart))


class CartItemAddView(APIView):
    """Add a product variant to cart with stock availability validation."""

    permission_classes = [IsCustomer]

    def post(self, request):
        serializer = AddCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        variant = get_object_or_404(
            ProductVariant.objects.select_related("product", "inventory"),
            id=serializer.validated_data["variant_id"],
        )
        product = variant.product
        if product.approval_status != Product.ApprovalStatus.APPROVED or not product.is_active or not variant.is_active:
            return Response({"detail": "Product is not available for purchase."}, status=status.HTTP_400_BAD_REQUEST)

        cart = _get_or_create_customer_cart(request.user)
        existing = CartItem.objects.filter(cart=cart, variant=variant).first()
        new_qty = serializer.validated_data["quantity"] + (existing.quantity if existing else 0)

        inv = getattr(variant, "inventory", None)
        available_stock = inv.available_stock if inv else 0
        if new_qty > available_stock:
            return Response(
                {"detail": f"Only {available_stock} unit(s) available in stock."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if existing:
            existing.quantity = new_qty
            existing.save(update_fields=["quantity", "updated_at"])
        else:
            CartItem.objects.create(cart=cart, variant=variant, quantity=new_qty)

        return Response(calculate_cart_summary(cart), status=status.HTTP_200_OK)


class CartItemDetailView(APIView):
    """Update quantity or remove a cart item."""

    permission_classes = [IsCustomer]

    def patch(self, request, item_id):
        serializer = UpdateCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        cart = _get_or_create_customer_cart(request.user)
        cart_item = get_object_or_404(CartItem.objects.select_related("variant__inventory"), id=item_id, cart=cart)

        qty = serializer.validated_data["quantity"]
        if qty == 0:
            cart_item.delete()
            return Response(calculate_cart_summary(cart))

        inv = getattr(cart_item.variant, "inventory", None)
        available_stock = inv.available_stock if inv else 0
        if qty > available_stock:
            return Response(
                {"detail": f"Only {available_stock} unit(s) available in stock."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cart_item.quantity = qty
        cart_item.save(update_fields=["quantity", "updated_at"])
        return Response(calculate_cart_summary(cart))

    def delete(self, request, item_id):
        cart = _get_or_create_customer_cart(request.user)
        cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)
        cart_item.delete()
        return Response(calculate_cart_summary(cart))


class CartApplyCouponView(APIView):
    """Validate and apply a coupon code to the customer's cart."""

    permission_classes = [IsCustomer]

    def post(self, request):
        serializer = ApplyCouponSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        code = serializer.validated_data["code"].strip().upper()
        coupon = Coupon.objects.filter(code__iexact=code).first()
        if not coupon:
            return Response({"detail": "Invalid coupon code."}, status=status.HTTP_400_BAD_REQUEST)

        cart = _get_or_create_customer_cart(request.user)
        # Build items_data via summary first to validate against current items
        summary_data = calculate_cart_summary(cart)
        if summary_data["item_count"] == 0:
            return Response({"detail": "Cannot apply coupon to an empty cart."}, status=status.HTTP_400_BAD_REQUEST)

        cart.coupon = coupon
        cart.save(update_fields=["coupon", "updated_at"])
        updated = calculate_cart_summary(cart)
        if updated.get("coupon_error"):
            cart.coupon = None
            cart.save(update_fields=["coupon", "updated_at"])
            return Response({"detail": updated["coupon_error"]}, status=status.HTTP_400_BAD_REQUEST)

        return Response(updated)


class CartRemoveCouponView(APIView):
    """Remove any applied coupon from the customer's cart."""

    permission_classes = [IsCustomer]

    def delete(self, request):
        cart = _get_or_create_customer_cart(request.user)
        cart.coupon = None
        cart.save(update_fields=["coupon", "updated_at"])
        return Response(calculate_cart_summary(cart))


class WishlistListCreateView(APIView):
    """List or add products to the authenticated user's wishlist."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        product_ids = WishlistItem.objects.filter(user=request.user).values_list("product_id", flat=True)
        products = (
            Product.objects.filter(id__in=product_ids, approval_status=Product.ApprovalStatus.APPROVED, is_active=True)
            .select_related("category", "seller")
            .prefetch_related("images", "variants__inventory")
        )
        from django.db.models import Min
        products = products.annotate(min_price=Min("variants__selling_price"))
        return Response(PublicProductListSerializer(products, many=True).data)

    def post(self, request):
        product_id = request.data.get("product_id")
        product = get_object_or_404(Product, id=product_id, approval_status=Product.ApprovalStatus.APPROVED, is_active=True)
        WishlistItem.objects.get_or_create(user=request.user, product=product)
        return Response({"status": "added", "product_id": str(product.id)}, status=status.HTTP_201_CREATED)


class WishlistDeleteView(APIView):
    """Remove a product from the authenticated user's wishlist."""

    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, product_id):
        WishlistItem.objects.filter(user=request.user, product_id=product_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
