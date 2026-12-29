from django.contrib import admin

from .models import SellerProfile


@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):
    list_display = (
        "business_name",
        "user",
        "business_type",
        "verification_status",
        "created_at",
        "status_updated_at",
    )
    list_filter = ("verification_status", "business_type", "created_at")
    search_fields = (
        "business_name",
        "user__email",
        "user__full_name",
        "user__mobile_number",
        "gst_number",
    )
    list_select_related = ("user",)
    readonly_fields = ("created_at", "updated_at", "status_updated_at")
    fieldsets = (
        (
            "Seller",
            {
                "fields": (
                    "user",
                    "business_name",
                    "business_type",
                    "verification_status",
                    "admin_notes",
                )
            },
        ),
        ("Business address", {"fields": ("address", "city", "state", "postal_code")}),
        ("Business details", {"fields": ("gst_number", "business_logo")}),
        ("Timestamps", {"fields": ("created_at", "updated_at", "status_updated_at")}),
    )
