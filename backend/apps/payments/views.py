import json
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.orders.serializers import OrderSerializer
from apps.payments.razorpay_client import verify_webhook_signature
from apps.payments.serializers import RazorpayFailSerializer, RazorpayVerifySerializer
from apps.payments.services import capture_razorpay_payment, fail_razorpay_payment, process_webhook_event
from apps.users.permissions import IsCustomer


class RazorpayVerifyView(APIView):
    """Server-side verification of Razorpay checkout payment signature."""

    permission_classes = [IsCustomer]

    def post(self, request):
        serializer = RazorpayVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order = capture_razorpay_payment(
            razorpay_order_id=serializer.validated_data["razorpay_order_id"],
            razorpay_payment_id=serializer.validated_data["razorpay_payment_id"],
            razorpay_signature=serializer.validated_data["razorpay_signature"],
            from_webhook=False,
            user=request.user,
            request=request,
        )
        return Response({"order": OrderSerializer(order).data})


class RazorpayFailView(APIView):
    """Handles frontend-reported payment failure/cancellation by releasing reserved stock."""

    permission_classes = [IsCustomer]

    def post(self, request):
        serializer = RazorpayFailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order = fail_razorpay_payment(
            razorpay_order_id=serializer.validated_data["razorpay_order_id"],
            user=request.user,
            raw_payload={"reason": serializer.validated_data.get("reason", "Payment failed or cancelled")},
            request=request,
        )
        return Response({"order": OrderSerializer(order).data})


class RazorpayWebhookView(APIView):
    """HMAC-SHA256 verified and idempotent Razorpay webhook endpoint."""

    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request):
        signature = request.headers.get("X-Razorpay-Signature", "")
        if not verify_webhook_signature(raw_body=request.body, signature=signature):
            return Response({"detail": "Invalid webhook signature."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            payload = json.loads(request.body.decode("utf-8"))
        except Exception:
            return Response({"detail": "Invalid JSON payload."}, status=status.HTTP_400_BAD_REQUEST)

        event_id = request.headers.get("X-Razorpay-Event-Id") or payload.get("event_id")
        event_type = payload.get("event", "")
        if not event_id or not event_type:
            return Response({"detail": "Missing event_id or event type."}, status=status.HTTP_400_BAD_REQUEST)

        processed = process_webhook_event(
            event_id=event_id,
            event_type=event_type,
            payload=payload,
            request=request,
        )
        return Response({"status": "processed" if processed else "duplicate_ignored"}, status=status.HTTP_200_OK)
