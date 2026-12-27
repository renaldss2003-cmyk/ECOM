from django.contrib import admin

from .models import DeliveryPartnerProfile


@admin.register(DeliveryPartnerProfile)
class DeliveryPartnerProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "vehicle_type",
        "verification_status",
        "created_at",
        "status_updated_at",
    )
    list_filter = ("verification_status", "vehicle_type", "created_at")
    search_fields = (
        "user__email",
        "user__full_name",
        "user__mobile_number",
        "vehicle_registration_number",
        "driving_license_number",
    )
    readonly_fields = ("created_at", "updated_at", "status_updated_at")
    fieldsets = (
        ("Partner", {"fields": ("user", "verification_status", "admin_notes")}),
        ("Address", {"fields": ("address", "city", "state")}),
        ("Vehicle", {
            "fields": (
                "vehicle_type",
                "vehicle_registration_number",
                "driving_license_number",
            )
        }),
        ("Documents", {
            "fields": (
                "profile_photo",
                "driving_license_document",
                "vehicle_rc_document",
                "identity_proof_document",
            )
        }),
        ("Timestamps", {"fields": ("created_at", "updated_at", "status_updated_at")}),
    )

