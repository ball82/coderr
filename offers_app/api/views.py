from django.db.models import Min
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, viewsets
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny, IsAuthenticated

from offers_app.models import Offer, OfferDetail
from .filters import OfferFilter
from .pagination import OfferPagination
from .permissions import IsBusinessUser, IsOfferOwner
from .serializers import (
    OfferDetailSerializer,
    OfferListSerializer,
    OfferSerializer,
    OfferWriteSerializer,
)


class OfferViewSet(viewsets.ModelViewSet):
    """List, create, show, update and delete offers."""

    queryset = Offer.objects.annotate(
        min_price=Min("details__price"),
        min_delivery_time=Min("details__delivery_time_in_days"),
    ).select_related("user").prefetch_related("details").order_by(
        "-updated_at"
    )
    serializer_class = OfferSerializer
    pagination_class = OfferPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = OfferFilter
    search_fields = ["title", "description"]
    ordering_fields = ["updated_at", "min_price"]
    http_method_names = ["get", "post", "patch", "delete", "options"]

    def get_serializer_class(self):
        """Use a different serializer for list, detail and writing."""
        if self.action == "list":
            return OfferListSerializer
        if self.action == "retrieve":
            return OfferSerializer
        return OfferWriteSerializer

    def get_permissions(self):
        """Choose the permissions that fit the current action."""
        if self.action == "list":
            return [AllowAny()]
        if self.action == "create":
            return [IsAuthenticated(), IsBusinessUser()]
        if self.action in ["partial_update", "destroy"]:
            return [IsAuthenticated(), IsOfferOwner()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        """Save the logged in user as the creator of the offer."""
        serializer.save(user=self.request.user)


class OfferDetailView(generics.RetrieveAPIView):
    """Shows one package of an offer."""

    queryset = OfferDetail.objects.all()
    serializer_class = OfferDetailSerializer
    permission_classes = [IsAuthenticated]
