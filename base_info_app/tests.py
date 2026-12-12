from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from offers_app.models import Offer
from profile_app.models import Profile
from reviews_app.models import Review


def create_user(username, profile_type):
    """Create a user with a profile of the given type."""
    user = User.objects.create_user(username=username, password="pw123456")
    Profile.objects.create(user=user, type=profile_type)
    return user


class BaseInfoTests(APITestCase):
    """Tests for GET /api/base-info/."""

    def setUp(self):
        """Prepare the URL of the endpoint."""
        self.url = reverse("base-info")

    def test_empty_platform(self):
        """Without data every value is 0, also the average rating."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {
            "review_count": 0, "average_rating": 0,
            "business_profile_count": 0, "offer_count": 0,
        })

    def create_reviews(self):
        """Create kevin with three reviews from customers (5, 4 and 4)."""
        kevin = create_user("kevin", "business")
        for name, rating in [("andrey", 5), ("maria", 4), ("tom", 4)]:
            Review.objects.create(
                business_user=kevin, reviewer=create_user(name, "customer"),
                rating=rating,
            )
        return kevin

    def test_counts_and_rounded_average(self):
        """Everyone sees the counts, the average has one decimal place."""
        kevin = self.create_reviews()
        create_user("anna", "business")
        Offer.objects.create(user=kevin, title="Logo Design")
        response = self.client.get(self.url)
        self.assertEqual(response.data, {
            "review_count": 3, "average_rating": 4.3,
            "business_profile_count": 2, "offer_count": 1,
        })
