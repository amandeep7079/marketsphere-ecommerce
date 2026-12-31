from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.sellers.admin_views import (
    AdminCommissionRuleViewSet,
    AdminCustomerViewSet,
    AdminDashboardView,
    AdminOrderListView,
    AdminPaymentListView,
    AdminRefundViewSet,
    AdminSellerViewSet,
    AdminSubOrderTransitionView,
)

router = DefaultRouter()
router.register("admin/customers", AdminCustomerViewSet, basename="admin-customer")
router.register("admin/sellers", AdminSellerViewSet, basename="admin-seller")
router.register("admin/refunds", AdminRefundViewSet, basename="admin-refund")
router.register("admin/commissions", AdminCommissionRuleViewSet, basename="admin-commission")

urlpatterns = [
    path("admin/dashboard/", AdminDashboardView.as_view(), name="admin-dashboard"),
    path("admin/orders/", AdminOrderListView.as_view(), name="admin-order-list"),
    path("admin/sub-orders/<uuid:pk>/transition/", AdminSubOrderTransitionView.as_view(), name="admin-suborder-transition"),
    path("admin/payments/", AdminPaymentListView.as_view(), name="admin-payment-list"),
    path("", include(router.urls)),
]
