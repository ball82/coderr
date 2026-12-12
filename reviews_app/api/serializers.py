from django.contrib.auth.models import User
from rest_framework import serializers

from reviews_app.models import Review


class ReviewSerializer(serializers.ModelSerializer):
    """Shows a review and creates a new one."""

    business_user = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(profile__type="business")
    )

    class Meta:
        model = Review
        fields = [
            "id", "business_user", "reviewer", "rating", "description",
            "created_at", "updated_at",
        ]
        read_only_fields = ["reviewer"]

    def validate_business_user(self, value):
        """A customer may review each business user only once."""
        reviewer = self.context["request"].user
        if Review.objects.filter(
            business_user=value, reviewer=reviewer
        ).exists():
            raise serializers.ValidationError(
                "You have already reviewed this business user."
            )
        return value


class ReviewUpdateSerializer(serializers.ModelSerializer):
    """Changes only rating and description of a review."""

    class Meta:
        model = Review
        fields = ["rating", "description"]

    def validate(self, attrs):
        """Reject every field except rating and description."""
        if not set(self.initial_data) <= {"rating", "description"}:
            raise serializers.ValidationError(
                "Only 'rating' and 'description' can be updated."
            )
        return attrs

    def to_representation(self, instance):
        """Answer with the full review."""
        return ReviewSerializer(instance, context=self.context).data
