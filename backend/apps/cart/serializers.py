from rest_framework import serializers


class AddCartItemSerializer(serializers.Serializer):
    variant_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1, max_value=50, default=1)


class UpdateCartItemSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=0, max_value=50)


class ApplyCouponSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=40)
