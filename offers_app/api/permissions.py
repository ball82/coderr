from rest_framework.permissions import BasePermission


class IsBusinessUser(BasePermission):
    """Only users with a business profile may pass."""

    message = "Only business users can create offers."

    def has_permission(self, request, view):
        """Check the profile type of the logged in user."""
        profile = getattr(request.user, "profile", None)
        return profile is not None and profile.type == "business"


class IsOfferOwner(BasePermission):
    """Only the creator of an offer may change or delete it."""

    def has_object_permission(self, request, view, obj):
        """Compare the creator of the offer with the logged in user."""
        return obj.user == request.user
