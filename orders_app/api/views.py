from django.contrib.auth.models import User
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from orders_app.models import Order
from .permissions import IsCustomerUser, IsOrderBusinessUser
from .serializers import (
    OrderCreateSerializer,
    OrderSerializer,
    OrderStatusSerializer,
)


class OrderViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """List, create and update the status of orders."""

    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    http_method_names = ["get", "post", "patch", "options"]

    def get_queryset(self):
        """The list only shows orders of the logged in user."""
        if self.action == "list":
            user = self.request.user
            return Order.objects.filter(
                Q(customer_user=user) | Q(business_user=user)
            )
        return Order.objects.all()

    def get_serializer_class(self):
        """Use a different serializer for list, create and update."""
        if self.action == "create":
            return OrderCreateSerializer
        if self.action == "partial_update":
            return OrderStatusSerializer
        return OrderSerializer

    def get_permissions(self):
        """Choose the permissions that fit the current action."""
        if self.action == "create":
            return [IsAuthenticated(), IsCustomerUser()]
        if self.action == "partial_update":
            return [IsAuthenticated(), IsOrderBusinessUser()]
        return [IsAuthenticated()]


class BaseOrderCountView(APIView):
    """Counts the orders of a business user with a given status."""

    order_status = None
    response_key = None

    def get(self, request, business_user_id):
        """Return the number of orders, or 404 if there is no such user."""
        business_user = get_object_or_404(
            User, pk=business_user_id, profile__type="business"
        )
        count = Order.objects.filter(
            business_user=business_user, status=self.order_status
        ).count()
        return Response({self.response_key: count})


class OrderCountView(BaseOrderCountView):
    """Number of orders in progress."""

    order_status = "in_progress"
    response_key = "order_count"


class CompletedOrderCountView(BaseOrderCountView):
    """Number of completed orders."""

    order_status = "completed"
    response_key = "completed_order_count"
