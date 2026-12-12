from django.shortcuts import get_object_or_404
from rest_framework import serializers

from offers_app.models import OfferDetail
from orders_app.models import Order

COPIED_FIELDS = [
    "title", "revisions", "delivery_time_in_days", "price", "features",
    "offer_type",
]


class OrderSerializer(serializers.ModelSerializer):
    """Read view of one order with all its fields."""

    class Meta:
        model = Order
        fields = [
            "id", "customer_user", "business_user", "title", "revisions",
            "delivery_time_in_days", "price", "features", "offer_type",
            "status", "created_at", "updated_at",
        ]
        read_only_fields = fields


class OrderCreateSerializer(serializers.Serializer):
    """Creates an order from the id of an offer detail."""

    offer_detail_id = serializers.IntegerField()

    def create(self, validated_data):
        """Copy the values of the offer detail into a new order."""
        detail = get_object_or_404(
            OfferDetail.objects.select_related("offer"),
            pk=validated_data["offer_detail_id"],
        )
        copied = {field: getattr(detail, field) for field in COPIED_FIELDS}
        return Order.objects.create(
            customer_user=self.context["request"].user,
            business_user=detail.offer.user,
            **copied,
        )

    def to_representation(self, instance):
        """Answer with the full order, not only the offer_detail_id."""
        return OrderSerializer(instance).data


class OrderStatusSerializer(serializers.ModelSerializer):
    """Changes only the status of an order."""

    class Meta:
        model = Order
        fields = ["status"]

    def validate(self, attrs):
        """Allow exactly one field in the request: status."""
        if set(self.initial_data) != {"status"}:
            raise serializers.ValidationError(
                "Only the field 'status' can be updated."
            )
        return attrs

    def to_representation(self, instance):
        """Answer with the full order, not only the status."""
        return OrderSerializer(instance).data
