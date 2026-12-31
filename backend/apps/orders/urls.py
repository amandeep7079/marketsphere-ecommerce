from django.urls import path
from apps.orders.views import (
    CheckoutView,
    CustomerOrderDetailView,
    CustomerOrderInvoiceView,
    CustomerOrderListView,
    CustomerReturnRequestView,
    CustomerSubOrderCancelView,
)

urlpatterns = [
    path("checkout/", CheckoutView.as_view(), name="checkout"),
    path("orders/", CustomerOrderListView.as_view(), name="customer-order-list"),
    path("orders/<str:order_number>/", CustomerOrderDetailView.as_view(), name="customer-order-detail"),
    path("orders/<str:order_number>/invoice/", CustomerOrderInvoiceView.as_view(), name="customer-order-invoice"),
    path("sub-orders/<uuid:pk>/cancel/", CustomerSubOrderCancelView.as_view(), name="customer-suborder-cancel"),
    path("sub-orders/<uuid:pk>/returns/", CustomerReturnRequestView.as_view(), name="customer-suborder-return"),
]
