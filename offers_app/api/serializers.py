from django.contrib.auth.models import User
from rest_framework import serializers

from offers_app.models import Offer, OfferDetail

OFFER_TYPES = {"basic", "standard", "premium"}


class OfferDetailSerializer(serializers.ModelSerializer):
    """All data of one package (basic, standard or premium)."""

    features = serializers.ListField(child=serializers.CharField())

    class Meta:
        model = OfferDetail
        fields = [
            "id", "title", "revisions", "delivery_time_in_days", "price",
            "features", "offer_type",
        ]


class OfferDetailLinkSerializer(serializers.ModelSerializer):
    """Only the id and the URL of a package."""

    url = serializers.HyperlinkedIdentityField(view_name="offerdetail-detail")

    class Meta:
        model = OfferDetail
        fields = ["id", "url"]


class UserDetailsSerializer(serializers.ModelSerializer):
    """Name fields of the user who created an offer."""

    class Meta:
        model = User
        fields = ["first_name", "last_name", "username"]


class OfferSerializer(serializers.ModelSerializer):
    """Read view of one offer with links to its packages."""

    details = OfferDetailLinkSerializer(many=True, read_only=True)
    min_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )
    min_delivery_time = serializers.IntegerField(read_only=True)

    class Meta:
        model = Offer
        fields = [
            "id", "user", "title", "image", "description", "created_at",
            "updated_at", "details", "min_price", "min_delivery_time",
        ]


class OfferListSerializer(OfferSerializer):
    """Read view for the offer list, with the creator's names."""

    user_details = UserDetailsSerializer(source="user", read_only=True)

    class Meta(OfferSerializer.Meta):
        fields = OfferSerializer.Meta.fields + ["user_details"]


class OfferWriteSerializer(serializers.ModelSerializer):
    """Creates and updates an offer together with its packages."""

    details = OfferDetailSerializer(many=True, required=False)

    class Meta:
        model = Offer
        fields = ["id", "title", "image", "description", "details"]

    def validate_details(self, value):
        """Check the offer types of the sent packages."""
        types = [detail.get("offer_type") for detail in value]
        if None in types or len(types) != len(set(types)):
            raise serializers.ValidationError(
                "Every detail needs its own offer_type."
            )
        if self.instance is None and set(types) != OFFER_TYPES:
            raise serializers.ValidationError(
                "An offer needs a basic, a standard and a premium detail."
            )
        return value

    def validate(self, attrs):
        """A new offer must always come with its packages."""
        if self.instance is None and "details" not in attrs:
            raise serializers.ValidationError(
                {"details": "This field is required."}
            )
        return attrs

    def create(self, validated_data):
        """Create the offer and its three packages."""
        details = validated_data.pop("details")
        offer = Offer.objects.create(**validated_data)
        for detail in details:
            OfferDetail.objects.create(offer=offer, **detail)
        return offer

    def update(self, instance, validated_data):
        """Update the offer and the packages found by their offer_type."""
        for detail_data in validated_data.pop("details", []):
            detail = instance.details.get(offer_type=detail_data["offer_type"])
            for field, value in detail_data.items():
                setattr(detail, field, value)
            detail.save()
        return super().update(instance, validated_data)
