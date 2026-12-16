from django.contrib.auth.models import User
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics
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


class OrderListCreateView(generics.ListCreateAPIView):
    """Lists the orders of the logged in user and creates new ones."""

    def get_queryset(self):
        """Only show orders of the logged in user."""
        user = self.request.user
        return Order.objects.filter(
            Q(customer_user=user) | Q(business_user=user)
        )

    def get_serializer_class(self):
        """Use a different serializer for creating an order."""
        if self.request.method == "POST":
            return OrderCreateSerializer
        return OrderSerializer

    def get_permissions(self):
        """Only customers may create orders."""
        if self.request.method == "POST":
            return [IsAuthenticated(), IsCustomerUser()]
        return [IsAuthenticated()]


class OrderUpdateView(generics.UpdateAPIView):
    """Lets the business user change the status of an order."""

    queryset = Order.objects.all()
    serializer_class = OrderStatusSerializer
    permission_classes = [IsAuthenticated, IsOrderBusinessUser]
    http_method_names = ["patch", "options"]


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
