from django.contrib.auth.models import User
from django.test import TestCase

from profile_app.models import Profile


class ProfileModelTests(TestCase):
    """Tests for the Profile model."""

    def test_str_shows_username_and_type(self):
        """The admin shows e.g. 'kevin (business)'."""
        user = User.objects.create_user(username="kevin", password="pw")
        profile = Profile.objects.create(user=user, type="business")
        self.assertEqual(str(profile), "kevin (business)")
