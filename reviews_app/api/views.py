from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import IsAuthenticated

from reviews_app.models import Review
from .filters import ReviewFilter
from .permissions import IsCustomerUser, IsReviewer
from .serializers import ReviewSerializer, ReviewUpdateSerializer


class ReviewViewSet(viewsets.ModelViewSet):
    """List, create, update and delete reviews."""

    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = ReviewFilter
    ordering_fields = ["updated_at", "rating"]
    http_method_names = ["get", "post", "patch", "delete", "options"]

    def get_serializer_class(self):
        """Use a smaller serializer for updates."""
        if self.action == "partial_update":
            return ReviewUpdateSerializer
        return ReviewSerializer

    def get_permissions(self):
        """Choose the permissions that fit the current action."""
        if self.action == "create":
            return [IsAuthenticated(), IsCustomerUser()]
        if self.action in ["partial_update", "destroy"]:
            return [IsAuthenticated(), IsReviewer()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        """Save the logged in user as the author of the review."""
        serializer.save(reviewer=self.request.user)
