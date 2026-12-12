from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from offers_app.models import Offer, OfferDetail
from profile_app.models import Profile


def create_user(username, profile_type):
    """Create a user with a profile of the given type."""
    user = User.objects.create_user(username=username, password="pw123456")
    Profile.objects.create(user=user, type=profile_type)
    return user


def detail_data(offer_type, price, days):
    """Return the request data for one package."""
    return {
        "title": f"{offer_type} package", "revisions": -1,
        "delivery_time_in_days": days, "price": price,
        "features": ["Logo"], "offer_type": offer_type,
    }


def offer_data():
    """Return valid request data for a new offer."""
    return {
        "title": "Logo Design", "description": "Nice logos",
        "details": [
            detail_data("basic", 100, 5),
            detail_data("standard", 200, 7),
            detail_data("premium", 500, 10),
        ],
    }


def create_offer(user, title="Logo Design", prices=(100, 200, 500)):
    """Create an offer with three packages directly in the database."""
    offer = Offer.objects.create(user=user, title=title)
    types = ["basic", "standard", "premium"]
    for offer_type, price, days in zip(types, prices, [5, 7, 10]):
        OfferDetail.objects.create(offer=offer, **detail_data(
            offer_type, price, days))
    return offer


class OfferModelTests(APITestCase):
    """Tests for the __str__ methods of the offer models."""

    def test_str(self):
        """Offer and package show readable names."""
        offer = create_offer(create_user("kevin", "business"))
        self.assertEqual(str(offer), "Logo Design")
        self.assertEqual(str(offer.details.first()), "Logo Design (basic)")


class OfferListTests(APITestCase):
    """Tests for GET /api/offers/."""

    def setUp(self):
        """Create two offers of two different business users."""
        self.kevin = create_user("kevin", "business")
        self.anna = create_user("anna", "business")
        create_offer(self.kevin, "Logo Design", (100, 200, 500))
        create_offer(self.anna, "Website", (50, 300, 900))
        self.url = reverse("offer-list")

    def test_list_is_public_and_paginated(self):
        """Everyone can read the list, it has count and results."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        first = response.data["results"][0]
        self.assertIn("user_details", first)
        self.assertEqual(len(first["details"]), 3)

    def test_empty_params_are_ignored(self):
        """The frontend sends empty filter values."""
        url = self.url + "?creator_id=&search=&ordering=&page=1"
        response = self.client.get(url)
        self.assertEqual(response.data["count"], 2)

    def test_filter_by_creator(self):
        """creator_id only returns offers of that user."""
        response = self.client.get(self.url, {"creator_id": self.anna.id})
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["title"], "Website")

    def test_filter_min_price_and_delivery_time(self):
        """min_price and max_delivery_time use the cheapest package."""
        response = self.client.get(self.url, {"min_price": 80})
        self.assertEqual(response.data["count"], 1)
        response = self.client.get(self.url, {"max_delivery_time": 4})
        self.assertEqual(response.data["count"], 0)

    def test_search_and_ordering(self):
        """search finds titles, ordering sorts by min_price."""
        response = self.client.get(self.url, {"search": "web"})
        self.assertEqual(response.data["count"], 1)
        response = self.client.get(self.url, {"ordering": "min_price"})
        self.assertEqual(response.data["results"][0]["min_price"], 50)

    def test_invalid_param_returns_400(self):
        """A text instead of a number is a bad request."""
        response = self.client.get(self.url, {"creator_id": "abc"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class OfferCreateTests(APITestCase):
    """Tests for POST /api/offers/."""

    def setUp(self):
        """Log in as a business user."""
        self.business = create_user("kevin", "business")
        self.client.force_authenticate(self.business)
        self.url = reverse("offer-list")

    def test_create_offer(self):
        """A business user creates an offer with three packages."""
        response = self.client.post(self.url, offer_data(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(response.data["details"]), 3)
        self.assertEqual(Offer.objects.get().user, self.business)

    def test_create_needs_three_packages(self):
        """Less than three packages return 400."""
        data = offer_data()
        data["details"] = data["details"][:2]
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_without_details(self):
        """An offer without packages returns 400."""
        data = {"title": "Logo Design"}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_as_customer_forbidden(self):
        """Customers cannot create offers."""
        self.client.force_authenticate(create_user("andrey", "customer"))
        response = self.client.post(self.url, offer_data(), format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_unauthenticated(self):
        """Without a token no offer can be created."""
        self.client.force_authenticate(None)
        response = self.client.post(self.url, offer_data(), format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class OfferDetailTests(APITestCase):
    """Tests for GET, PATCH and DELETE /api/offers/{id}/."""

    def setUp(self):
        """Create an offer and log in as its owner."""
        self.owner = create_user("kevin", "business")
        self.offer = create_offer(self.owner)
        self.url = reverse("offer-detail", args=[self.offer.id])
        self.client.force_authenticate(self.owner)

    def test_retrieve_offer(self):
        """The offer is shown with min_price and package links."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["min_price"], 100)
        self.assertEqual(response.data["min_delivery_time"], 5)
        self.assertIn("/api/offerdetails/", response.data["details"][0]["url"])

    def test_retrieve_unknown_offer(self):
        """An unknown id returns 404."""
        url = reverse("offer-detail", args=[9999])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_patch_title_and_package(self):
        """The owner changes the title and one package by its offer_type."""
        basic_id = self.offer.details.get(offer_type="basic").id
        data = {"title": "New", "details": [
            {"offer_type": "basic", "price": 120, "revisions": 3}]}
        response = self.client.patch(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        basic = OfferDetail.objects.get(id=basic_id)
        self.assertEqual((basic.price, basic.revisions), (120, 3))
        self.assertEqual(response.data["title"], "New")

    def test_patch_package_without_offer_type(self):
        """A package without offer_type cannot be identified."""
        data = {"details": [{"price": 120}]}
        response = self.client.patch(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_by_other_user_forbidden(self):
        """Only the creator can change the offer."""
        self.client.force_authenticate(create_user("anna", "business"))
        response = self.client.patch(self.url, {"title": "x"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_delete_offer(self):
        """The owner deletes the offer and its packages."""
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(OfferDetail.objects.exists())

    def test_offerdetail_endpoint(self):
        """A single package can be read with all its data."""
        detail = self.offer.details.first()
        url = reverse("offerdetail-detail", args=[detail.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["features"], ["Logo"])
