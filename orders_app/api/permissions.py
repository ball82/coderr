from rest_framework.permissions import BasePermission


def has_profile_type(user, profile_type):
    """Check if the user has a profile of the given type."""
    profile = getattr(user, "profile", None)
    return profile is not None and profile.type == profile_type


class IsCustomerUser(BasePermission):
    """Only users with a customer profile may pass."""

    message = "Only customer users can create orders."

    def has_permission(self, request, view):
        """Check the profile type of the logged in user."""
        return has_profile_type(request.user, "customer")


class IsOrderBusinessUser(BasePermission):
    """Only the business user of an order may change it."""

    message = "Only the business user of this order can update it."

    def has_permission(self, request, view):
        """Check the profile type of the logged in user."""
        return has_profile_type(request.user, "business")

    def has_object_permission(self, request, view, obj):
        """Compare the business user of the order with the logged in user."""
        return obj.business_user == request.user
