from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """Admin view for user profiles."""
    list_display = ["user", "type", "location", "created_at"]
    list_filter = ["type"]
