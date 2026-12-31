from django.urls import path
from apps.reviews.views import ProductReviewListCreateView

urlpatterns = [
    path("products/<slug:slug>/reviews/", ProductReviewListCreateView.as_view(), name="product-reviews"),
]
