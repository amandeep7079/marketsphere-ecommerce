from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.sellers.views import (
    SellerDashboardView,
    SellerInventoryViewSet,
    SellerOnboardingView,
    SellerReturnListView,
    SellerReturnReviewView,
    SellerSettlementReportView,
    SellerSubOrderListView,
    SellerSubOrderTransitionView,
)

router = DefaultRouter()
router.register("seller/inventory", SellerInventoryViewSet, basename="seller-inventory")

urlpatterns = [
    path("seller/onboarding/", SellerOnboardingView.as_view(), name="seller-onboarding"),
    path("seller/dashboard/", SellerDashboardView.as_view(), name="seller-dashboard"),
    path("seller/sub-orders/", SellerSubOrderListView.as_view(), name="seller-suborder-list"),
    path("seller/sub-orders/<uuid:pk>/transition/", SellerSubOrderTransitionView.as_view(), name="seller-suborder-transition"),
    path("seller/returns/", SellerReturnListView.as_view(), name="seller-return-list"),
    path("seller/returns/<uuid:pk>/review/", SellerReturnReviewView.as_view(), name="seller-return-review"),
    path("seller/settlements/", SellerSettlementReportView.as_view(), name="seller-settlements"),
    path("", include(router.urls)),
]
