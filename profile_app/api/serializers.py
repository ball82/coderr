from django.contrib.auth.models import User
from rest_framework import serializers

from profile_app.models import Profile


class BaseProfileSerializer(serializers.ModelSerializer):
    """Adds the name fields of the related user to a profile."""

    username = serializers.CharField(source="user.username", read_only=True)
    first_name = serializers.CharField(
        source="user.first_name", required=False, allow_blank=True
    )
    last_name = serializers.CharField(
        source="user.last_name", required=False, allow_blank=True
    )


class ProfileSerializer(BaseProfileSerializer):
    """Shows and updates the full profile of one user."""

    email = serializers.EmailField(source="user.email", required=False)

    class Meta:
        model = Profile
        fields = [
            "user", "username", "first_name", "last_name", "file",
            "location", "tel", "description", "working_hours", "type",
            "email", "created_at",
        ]
        read_only_fields = ["user", "type", "created_at"]

    def validate_email(self, value):
        """Make sure no other user already uses this email."""
        others = User.objects.exclude(pk=self.instance.user.pk)
        if others.filter(email=value).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value

    def update(self, instance, validated_data):
        """Save the user fields on the user and the rest on the profile."""
        user_data = validated_data.pop("user", {})
        for field, value in user_data.items():
            setattr(instance.user, field, value)
        instance.user.save()
        return super().update(instance, validated_data)


class BusinessProfileListSerializer(BaseProfileSerializer):
    """Profile data shown in the list of all business users."""

    class Meta:
        model = Profile
        fields = [
            "user", "username", "first_name", "last_name", "file",
            "location", "tel", "description", "working_hours", "type",
        ]


class CustomerProfileListSerializer(BaseProfileSerializer):
    """Profile data shown in the list of all customers."""

    uploaded_at = serializers.DateTimeField(
        source="created_at", read_only=True
    )

    class Meta:
        model = Profile
        fields = [
            "user", "username", "first_name", "last_name", "file",
            "uploaded_at", "type",
        ]
