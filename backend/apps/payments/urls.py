from django.urls import path
from apps.payments.views import RazorpayFailView, RazorpayVerifyView, RazorpayWebhookView

urlpatterns = [
    path("payments/razorpay/verify/", RazorpayVerifyView.as_view(), name="razorpay-verify"),
    path("payments/razorpay/failed/", RazorpayFailView.as_view(), name="razorpay-fail"),
    path("payments/razorpay/webhook/", RazorpayWebhookView.as_view(), name="razorpay-webhook"),
]
