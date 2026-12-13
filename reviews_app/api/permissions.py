from rest_framework.permissions import BasePermission

from orders_app.api.permissions import IsCustomerUser as BaseCustomerUser


class IsCustomerUser(BaseCustomerUser):
    """Only users with a customer profile may write reviews."""

    message = "Only customer users can write reviews."


class IsReviewer(BasePermission):
    """Only the author of a review may change or delete it."""

    message = "Only the author of this review can change it."

    def has_object_permission(self, request, view, obj):
        """Compare the author of the review with the logged in user."""
        return obj.reviewer == request.user
