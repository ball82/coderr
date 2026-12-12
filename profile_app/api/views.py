from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from profile_app.models import Profile
from .permissions import IsOwnerOrReadOnly
from .serializers import (
    BusinessProfileListSerializer,
    CustomerProfileListSerializer,
    ProfileSerializer,
)


class ProfileDetailView(generics.RetrieveUpdateAPIView):
    """Shows one profile and lets the owner update it."""

    queryset = Profile.objects.select_related("user")
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
    lookup_field = "user"
    http_method_names = ["get", "patch", "options"]


class BusinessProfileListView(generics.ListAPIView):
    """Lists the profiles of all business users."""

    queryset = Profile.objects.filter(type="business").select_related("user")
    serializer_class = BusinessProfileListSerializer
    permission_classes = [IsAuthenticated]


class CustomerProfileListView(generics.ListAPIView):
    """Lists the profiles of all customers."""

    queryset = Profile.objects.filter(type="customer").select_related("user")
    serializer_class = CustomerProfileListSerializer
    permission_classes = [IsAuthenticated]
