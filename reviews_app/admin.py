from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Admin view for reviews."""

    list_display = ["reviewer", "business_user", "rating", "updated_at"]
    list_filter = ["rating"]
    search_fields = ["description"]
