from rest_framework import serializers
from apps.orders.models import Order, OrderItem, Shipment, SubOrder


class ShipmentInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shipment
        fields = ("id", "carrier_name", "tracking_number", "status", "shipped_at", "delivered_at")


class CheckoutSerializer(serializers.Serializer):
    address_id = serializers.UUIDField()
    payment_method = serializers.ChoiceField(choices=Order.PaymentMethod.choices)
    idempotency_key = serializers.CharField(max_length=100, required=False)


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ("id", "variant", "product_snapshot", "quantity", "unit_price", "tax_amount", "discount_allocated", "line_total")


class SubOrderSerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source="seller.store_name", read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)
    shipments = ShipmentInfoSerializer(many=True, read_only=True)

    class Meta:
        model = SubOrder
        fields = (
            "id",
            "sub_order_number",
            "seller",
            "seller_name",
            "status",
            "subtotal",
            "discount_allocated",
            "shipping_fee",
            "tax_total",
            "created_at",
            "items",
            "shipments",
        )


class OrderSerializer(serializers.ModelSerializer):
    sub_orders = SubOrderSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source="user.full_name", read_only=True)
    customer_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = Order
        fields = (
            "id",
            "order_number",
            "customer_name",
            "customer_email",
            "shipping_address_snapshot",
            "subtotal",
            "discount_total",
            "shipping_total",
            "tax_total",
            "grand_total",
            "payment_method",
            "payment_status",
            "created_at",
            "sub_orders",
        )
