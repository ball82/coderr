from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from profile_app.models import Profile
from reviews_app.models import Review


def create_user(username, profile_type):
    """Create a user with a profile of the given type."""
    user = User.objects.create_user(username=username, password="pw123456")
    Profile.objects.create(user=user, type=profile_type)
    return user


class ReviewTestCase(APITestCase):
    """Creates two customers, two business users and one review."""

    def setUp(self):
        """Andrey has already reviewed kevin."""
        self.andrey = create_user("andrey", "customer")
        self.maria = create_user("maria", "customer")
        self.kevin = create_user("kevin", "business")
        self.anna = create_user("anna", "business")
        self.review = Review.objects.create(
            business_user=self.kevin, reviewer=self.andrey, rating=4,
            description="Good work",
        )
        self.list_url = reverse("review-list")
        self.detail_url = reverse("review-detail", args=[self.review.id])


class ReviewModelTests(ReviewTestCase):
    """Tests for the __str__ method of the review model."""

    def test_str(self):
        """A review shows author, business user and rating."""
        self.assertEqual(str(self.review), "andrey -> kevin (4)")


class ReviewListTests(ReviewTestCase):
    """Tests for GET /api/reviews/."""

    def setUp(self):
        """Add a second review from maria for anna."""
        super().setUp()
        Review.objects.create(
            business_user=self.anna, reviewer=self.maria, rating=2)
        self.client.force_authenticate(self.andrey)

    def test_list_all_reviews(self):
        """Every logged in user sees all reviews with all fields."""
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        self.assertEqual(response.data[1]["reviewer"], self.andrey.id)

    def test_filter_by_business_user(self):
        """business_user_id only shows reviews for that user."""
        response = self.client.get(
            self.list_url, {"business_user_id": self.anna.id})
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["rating"], 2)

    def test_filter_by_reviewer(self):
        """reviewer_id only shows reviews written by that user."""
        response = self.client.get(
            self.list_url, {"reviewer_id": self.andrey.id})
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["business_user"], self.kevin.id)

    def test_ordering_by_rating(self):
        """ordering=-rating shows the best review first."""
        response = self.client.get(self.list_url, {"ordering": "-rating"})
        ratings = [review["rating"] for review in response.data]
        self.assertEqual(ratings, [4, 2])

    def test_anonymous_gets_401(self):
        """The list needs a login."""
        self.client.force_authenticate(None)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ReviewCreateTests(ReviewTestCase):
    """Tests for POST /api/reviews/."""

    def post(self, user, data):
        """Send a POST request as the given user."""
        self.client.force_authenticate(user)
        return self.client.post(self.list_url, data, format="json")

    def test_customer_creates_review(self):
        """The logged in customer becomes the reviewer."""
        data = {"business_user": self.kevin.id, "rating": 5,
                "description": "Great"}
        response = self.post(self.maria, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["reviewer"], self.maria.id)
        self.assertEqual(response.data["rating"], 5)

    def test_second_review_gives_400(self):
        """A customer can review a business user only once."""
        data = {"business_user": self.kevin.id, "rating": 5}
        response = self.post(self.andrey, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rating_out_of_range_gives_400(self):
        """The rating must be between 1 and 5."""
        response = self.post(self.maria, {"business_user": self.kevin.id,
                                          "rating": 6})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_customer_as_business_user_gives_400(self):
        """Only business users can be reviewed."""
        response = self.post(self.maria, {"business_user": self.andrey.id,
                                          "rating": 5})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_business_user_gets_403(self):
        """Business users cannot write reviews."""
        response = self.post(self.anna, {"business_user": self.kevin.id,
                                         "rating": 5})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_gets_401(self):
        """Writing a review needs a login."""
        response = self.client.post(self.list_url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ReviewUpdateDeleteTests(ReviewTestCase):
    """Tests for PATCH and DELETE /api/reviews/{id}/."""

    def patch(self, user, data):
        """Send a PATCH request as the given user."""
        self.client.force_authenticate(user)
        return self.client.patch(self.detail_url, data, format="json")

    def test_author_updates_review(self):
        """The author can change rating and description."""
        response = self.patch(self.andrey, {"rating": 5,
                                            "description": "Even better"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["rating"], 5)
        self.assertEqual(response.data["business_user"], self.kevin.id)

    def test_other_fields_give_400(self):
        """The business user of a review cannot be changed."""
        response = self.patch(self.andrey, {"business_user": self.anna.id})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_other_user_cannot_update(self):
        """Only the author may change a review."""
        response = self.patch(self.maria, {"rating": 1})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unknown_review_gives_404(self):
        """A review id that does not exist gives 404."""
        self.client.force_authenticate(self.andrey)
        url = reverse("review-detail", args=[999])
        response = self.client.patch(url, {"rating": 1}, format="json")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_author_deletes_review(self):
        """The author can delete the review."""
        self.client.force_authenticate(self.andrey)
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Review.objects.exists())

    def test_other_user_cannot_delete(self):
        """Only the author may delete a review."""
        self.client.force_authenticate(self.kevin)
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_gets_401(self):
        """Changing a review needs a login."""
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
