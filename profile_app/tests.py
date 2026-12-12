import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from profile_app.models import Profile


def create_user_with_profile(username, profile_type):
    """Create a user together with a profile of the given type."""
    user = User.objects.create_user(
        username=username, email=f"{username}@mail.de", password="pw123456"
    )
    Profile.objects.create(user=user, type=profile_type)
    return user


class ProfileModelTests(TestCase):
    """Tests for the Profile model."""

    def test_str_shows_username_and_type(self):
        """The admin shows e.g. 'kevin (business)'."""
        user = create_user_with_profile("kevin", "business")
        self.assertEqual(str(user.profile), "kevin (business)")


class ProfileDetailTests(APITestCase):
    """Tests for GET and PATCH /api/profile/{pk}/."""

    def setUp(self):
        """Create an owner, another user and log in as the owner."""
        self.owner = create_user_with_profile("owner", "business")
        self.other = create_user_with_profile("other", "customer")
        self.url = reverse("profile-detail", args=[self.owner.id])
        self.client.force_authenticate(self.owner)

    def test_get_profile_has_no_null_fields(self):
        """Empty text fields are returned as '' instead of null."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for field in ["first_name", "last_name", "location", "tel",
                      "description", "working_hours"]:
            self.assertEqual(response.data[field], "")

    def test_get_profile_unauthenticated(self):
        """Without a token the profile cannot be read."""
        self.client.force_authenticate(None)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_profile_not_found(self):
        """An unknown user id returns 404."""
        url = reverse("profile-detail", args=[9999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_own_profile(self):
        """The owner can change profile and user fields."""
        data = {"first_name": "Max", "location": "Berlin",
                "email": "new@mail.de"}
        response = self.client.patch(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.first_name, "Max")
        self.assertEqual(self.owner.email, "new@mail.de")
        self.assertEqual(response.data["location"], "Berlin")

    def test_patch_other_profile_forbidden(self):
        """Another user cannot change the profile."""
        self.client.force_authenticate(self.other)
        response = self.client.patch(self.url, {"tel": "1"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_patch_email_already_used(self):
        """The email of another user cannot be taken."""
        data = {"email": "other@mail.de"}
        response = self.client.patch(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_patch_with_file_upload(self):
        """The frontend sends multipart form data with a picture."""
        picture = SimpleUploadedFile("me.jpg", b"img", "image/jpeg")
        data = {"file": picture, "tel": "12345"}
        response = self.client.patch(self.url, data, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("profile_pictures/me", response.data["file"])


class ProfileListTests(APITestCase):
    """Tests for the business and customer profile lists."""

    def setUp(self):
        """Create one business and one customer user."""
        self.business = create_user_with_profile("kevin", "business")
        create_user_with_profile("andrey", "customer")
        self.client.force_authenticate(self.business)

    def test_business_list(self):
        """Only business profiles are listed."""
        response = self.client.get(reverse("business-profiles"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["username"], "kevin")

    def test_customer_list(self):
        """Only customer profiles are listed, with uploaded_at."""
        response = self.client.get(reverse("customer-profiles"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertIn("uploaded_at", response.data[0])

    def test_lists_unauthenticated(self):
        """Without a token the lists cannot be read."""
        self.client.force_authenticate(None)
        response = self.client.get(reverse("business-profiles"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
