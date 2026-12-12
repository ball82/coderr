from django.contrib import admin

from .models import Offer, OfferDetail


class OfferDetailInline(admin.TabularInline):
    """Shows the three packages directly inside an offer."""

    model = OfferDetail
    extra = 0


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    """Admin view for offers."""

    list_display = ["title", "user", "updated_at"]
    search_fields = ["title", "description"]
    inlines = [OfferDetailInline]
