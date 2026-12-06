from django.contrib.auth.models import User
from django.db import models


class Profile(models.Model):
    """Extra information for a user: customer or business."""

    TYPE_CHOICES = [
        ("customer", "Customer"),
        ("business", "Business"),
    ]

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="profile"
    )
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    file = models.FileField(
        upload_to="profile_pictures/", blank=True, null=True
    )
    location = models.CharField(max_length=100, blank=True, default="")
    tel = models.CharField(max_length=30, blank=True, default="")
    description = models.TextField(blank=True, default="")
    working_hours = models.CharField(max_length=50, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Profile"
        verbose_name_plural = "Profiles"
        ordering = ["id"]

    def __str__(self):
        """Show e.g. 'kevin (business)' in the admin."""
        return f"{self.user.username} ({self.type})"
