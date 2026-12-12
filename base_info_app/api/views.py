from django.db.models import Avg
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from offers_app.models import Offer
from profile_app.models import Profile
from reviews_app.models import Review


class BaseInfoView(APIView):
    """Key figures of the platform for the start page."""

    permission_classes = [AllowAny]

    def get(self, request):
        """Count reviews, business profiles and offers."""
        average = Review.objects.aggregate(average=Avg("rating"))["average"]
        return Response({
            "review_count": Review.objects.count(),
            "average_rating": round(average or 0, 1),
            "business_profile_count": Profile.objects.filter(
                type="business"
            ).count(),
            "offer_count": Offer.objects.count(),
        })
