from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from profile_app.models import Profile


class RegistrationTests(APITestCase):
    """Tests for POST /api/registration/."""

    def setUp(self):
        """Prepare the URL and valid registration data."""
        self.url = reverse("registration")
        self.data = {
            "username": "testuser",
            "email": "test@example.com",
            "password": "test1234",
            "repeated_password": "test1234",
            "type": "customer",
        }

    def test_registration_success(self):
        """A new user gets a token, status 201 and a profile."""
        response = self.client.post(self.url, self.data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            set(response.data), {"token", "username", "email", "user_id"}
        )
        profile = Profile.objects.get(user__username="testuser")
        self.assertEqual(profile.type, "customer")

    def test_registration_passwords_do_not_match(self):
        """Different passwords return status 400."""
        self.data["repeated_password"] = "other1234"
        response = self.client.post(self.url, self.data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_registration_duplicate_user(self):
        """The same username and email cannot be used twice."""
        self.client.post(self.url, self.data, format="json")
        response = self.client.post(self.url, self.data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)
        self.assertIn("email", response.data)

    def test_registration_invalid_type(self):
        """A type other than customer or business returns 400."""
        self.data["type"] = "admin"
        response = self.client.post(self.url, self.data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_registration_without_email(self):
        """The email field is required."""
        del self.data["email"]
        response = self.client.post(self.url, self.data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class LoginTests(APITestCase):
    """Tests for POST /api/login/."""

    def setUp(self):
        """Create a user that can log in."""
        self.url = reverse("login")
        User.objects.create_user(
            username="testuser", email="test@example.com",
            password="test1234",
        )

    def test_login_success(self):
        """Correct username and password return a token and status 200."""
        data = {"username": "testuser", "password": "test1234"}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("token", response.data)
        self.assertEqual(response.data["username"], "testuser")

    def test_login_wrong_password(self):
        """A wrong password returns status 400."""
        data = {"username": "testuser", "password": "wrong"}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
