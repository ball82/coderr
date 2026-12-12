from rest_framework.permissions import BasePermission


class IsCustomerUser(BasePermission):
    """Only users with a customer profile may pass."""

    message = "Only customer users can write reviews."

    def has_permission(self, request, view):
        """Check the profile type of the logged in user."""
        profile = getattr(request.user, "profile", None)
        return profile is not None and profile.type == "customer"


class IsReviewer(BasePermission):
    """Only the author of a review may change or delete it."""

    message = "Only the author of this review can change it."

    def has_object_permission(self, request, view, obj):
        """Compare the author of the review with the logged in user."""
        return obj.reviewer == request.user
