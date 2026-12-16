from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from offers_app.models import Offer, OfferDetail
from orders_app.models import Order
from profile_app.models import Profile


def create_user(username, profile_type):
    """Create a user with a profile of the given type."""
    user = User.objects.create_user(username=username, password="pw123456")
    Profile.objects.create(user=user, type=profile_type)
    return user


def create_detail(business_user):
    """Create an offer with one basic package and return the package."""
    offer = Offer.objects.create(user=business_user, title="Logo Design")
    return OfferDetail.objects.create(
        offer=offer, title="Basic Logo", revisions=3,
        delivery_time_in_days=5, price=150, features=["Logo"],
        offer_type="basic",
    )


def create_order(customer, business, order_status="in_progress"):
    """Create an order directly in the database."""
    return Order.objects.create(
        customer_user=customer, business_user=business, title="Basic Logo",
        revisions=3, delivery_time_in_days=5, price=150, features=["Logo"],
        offer_type="basic", status=order_status,
    )


class OrderTestCase(APITestCase):
    """Creates one customer, two business users and one order."""

    def setUp(self):
        """Prepare users and an order between andrey and kevin."""
        self.andrey = create_user("andrey", "customer")
        self.kevin = create_user("kevin", "business")
        self.anna = create_user("anna", "business")
        self.order = create_order(self.andrey, self.kevin)
        self.list_url = reverse("order-list")
        self.detail_url = reverse("order-detail", args=[self.order.id])


class OrderModelTests(OrderTestCase):
    """Tests for the __str__ method of the order model."""

    def test_str(self):
        """An order shows its title and status."""
        self.assertEqual(str(self.order), "Basic Logo (in_progress)")


class OrderListTests(OrderTestCase):
    """Tests for GET /api/orders/."""

    def test_customer_sees_own_orders(self):
        """The customer sees the order with all fields."""
        self.client.force_authenticate(self.andrey)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["business_user"], self.kevin.id)
        self.assertEqual(response.data[0]["price"], 150)

    def test_business_sees_own_orders(self):
        """The business user of the order sees it too."""
        self.client.force_authenticate(self.kevin)
        response = self.client.get(self.list_url)
        self.assertEqual(len(response.data), 1)

    def test_other_user_sees_nothing(self):
        """Orders of other users are hidden."""
        self.client.force_authenticate(self.anna)
        response = self.client.get(self.list_url)
        self.assertEqual(response.data, [])

    def test_anonymous_gets_401(self):
        """The list needs a login."""
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class OrderCreateTests(OrderTestCase):
    """Tests for POST /api/orders/."""

    def test_customer_creates_order_from_detail(self):
        """The order copies the values of the offer detail."""
        detail = create_detail(self.anna)
        self.client.force_authenticate(self.andrey)
        response = self.client.post(
            self.list_url, {"offer_detail_id": detail.id}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["customer_user"], self.andrey.id)
        self.assertEqual(response.data["business_user"], self.anna.id)
        self.assertEqual(response.data["title"], "Basic Logo")
        self.assertEqual(response.data["status"], "in_progress")

    def test_missing_detail_id_gives_400(self):
        """Without offer_detail_id the request is invalid."""
        self.client.force_authenticate(self.andrey)
        response = self.client.post(self.list_url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unknown_detail_gives_404(self):
        """A detail id that does not exist gives 404."""
        self.client.force_authenticate(self.andrey)
        response = self.client.post(
            self.list_url, {"offer_detail_id": 999}, format="json")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_business_user_gets_403(self):
        """Business users cannot order."""
        detail = create_detail(self.anna)
        self.client.force_authenticate(self.kevin)
        response = self.client.post(
            self.list_url, {"offer_detail_id": detail.id}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_gets_401(self):
        """Creating an order needs a login."""
        response = self.client.post(
            self.list_url, {"offer_detail_id": 1}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class OrderUpdateTests(OrderTestCase):
    """Tests for PATCH /api/orders/{id}/."""

    def patch(self, user, data):
        """Send a PATCH request as the given user."""
        self.client.force_authenticate(user)
        return self.client.patch(self.detail_url, data, format="json")

    def test_business_user_updates_status(self):
        """The business user of the order can change the status."""
        response = self.patch(self.kevin, {"status": "completed"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "completed")
        self.assertEqual(response.data["title"], "Basic Logo")

    def test_invalid_status_gives_400(self):
        """Only the three known status values are allowed."""
        response = self.patch(self.kevin, {"status": "done"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_other_fields_give_400(self):
        """Fields other than status are not allowed."""
        response = self.patch(self.kevin, {"status": "completed",
                                           "price": 1})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_customer_gets_403(self):
        """Customers cannot change the status."""
        response = self.patch(self.andrey, {"status": "completed"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_other_business_user_gets_403(self):
        """Only the business user of this order may change it."""
        response = self.patch(self.anna, {"status": "completed"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unknown_order_gives_404(self):
        """An order id that does not exist gives 404."""
        self.client.force_authenticate(self.kevin)
        url = reverse("order-detail", args=[999])
        response = self.client.patch(url, {"status": "completed"},
                                     format="json")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_customer_gets_404_for_unknown_order(self):
        """A missing order gives 404 for customers too, not 403."""
        self.client.force_authenticate(self.andrey)
        url = reverse("order-detail", args=[999])
        response = self.client.patch(url, {"status": "completed"},
                                     format="json")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_put_is_not_allowed(self):
        """Only PATCH is offered for updates."""
        self.client.force_authenticate(self.kevin)
        response = self.client.put(self.detail_url, {"status": "completed"},
                                   format="json")
        self.assertEqual(response.status_code,
                         status.HTTP_405_METHOD_NOT_ALLOWED)


class OrderCountTests(OrderTestCase):
    """Tests for the two order count endpoints."""

    def setUp(self):
        """Add a completed and a cancelled order for kevin."""
        super().setUp()
        create_order(self.andrey, self.kevin, "completed")
        create_order(self.andrey, self.kevin, "cancelled")
        self.client.force_authenticate(self.andrey)

    def test_order_count(self):
        """Only orders in progress are counted."""
        url = reverse("order-count", args=[self.kevin.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {"order_count": 1})

    def test_completed_order_count(self):
        """Only completed orders are counted."""
        url = reverse("completed-order-count", args=[self.kevin.id])
        response = self.client.get(url)
        self.assertEqual(response.data, {"completed_order_count": 1})

    def test_customer_id_gives_404(self):
        """A user without a business profile gives 404."""
        url = reverse("order-count", args=[self.andrey.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_anonymous_gets_401(self):
        """Counting needs a login."""
        self.client.force_authenticate(None)
        url = reverse("completed-order-count", args=[self.kevin.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
