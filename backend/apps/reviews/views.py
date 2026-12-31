from django.db import transaction
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import Product
from apps.orders.models import OrderItem, SubOrder
from apps.reviews.models import Review


class ReviewSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="user.full_name", read_only=True)

    class Meta:
        model = Review
        fields = ("id", "author_name", "rating", "title", "comment", "is_verified_purchase", "created_at")
        read_only_fields = ("id", "author_name", "is_verified_purchase", "created_at")


class ProductReviewListCreateView(APIView):
    """List reviews for a product (public) or submit a review (authenticated customer)."""

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def get(self, request, slug):
        product = get_object_or_404(Product, slug=slug, approval_status=Product.ApprovalStatus.APPROVED)
        reviews = Review.objects.filter(product=product).select_related("user")
        return Response(ReviewSerializer(reviews, many=True).data)

    @transaction.atomic
    def post(self, request, slug):
        product = get_object_or_404(Product, slug=slug, approval_status=Product.ApprovalStatus.APPROVED)
        if Review.objects.filter(product=product, user=request.user).exists():
            return Response({"detail": "You have already reviewed this product."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        verified_item = (
            OrderItem.objects.filter(
                sub_order__order__user=request.user,
                sub_order__status=SubOrder.Status.DELIVERED,
                variant__product=product,
            )
            .first()
        )
        review = serializer.save(
            product=product,
            user=request.user,
            order_item=verified_item,
            is_verified_purchase=bool(verified_item),
        )
        agg = Review.objects.filter(product=product).aggregate(avg=Avg("rating"), cnt=Count("id"))
        product.avg_rating = round(agg["avg"] or 0, 2)
        product.review_count = agg["cnt"] or 0
        product.save(update_fields=["avg_rating", "review_count"])
        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)
