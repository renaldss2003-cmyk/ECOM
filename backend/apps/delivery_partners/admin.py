from django.contrib import admin

from .models import DeliveryOrder, DeliveryPartnerProfile
from .notifications import send_order_notification


@admin.action(description="Approve selected delivery partners")
def approve_selected(modeladmin, request, queryset):
    updated = 0
    for profile in queryset:
        profile.verification_status = (
            DeliveryPartnerProfile.VerificationStatus.APPROVED
        )
        profile.save()
        updated += 1
    modeladmin.message_user(
        request,
        f"{updated} delivery partner(s) approved.",
    )


@admin.action(description="Reject selected delivery partners")
def reject_selected(modeladmin, request, queryset):
    updated = 0
    for profile in queryset:
        profile.verification_status = (
            DeliveryPartnerProfile.VerificationStatus.REJECTED
        )
        if not profile.admin_notes.strip():
            profile.admin_notes = "Rejected by administrator."
        profile.save()
        updated += 1
    modeladmin.message_user(
        request,
        f"{updated} delivery partner(s) rejected.",
    )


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
    actions = (approve_selected, reject_selected)
    list_select_related = ("user",)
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


@admin.register(DeliveryOrder)
class DeliveryOrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "recipient_name",
        "assigned_to",
        "status",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = (
        "order_number",
        "recipient_name",
        "recipient_phone",
        "assigned_to__user__full_name",
        "assigned_to__user__email",
    )
    list_select_related = ("assigned_to__user",)
    readonly_fields = (
        "tracking_token",
        "created_at",
        "updated_at",
        "status",
        "last_location_latitude",
        "last_location_longitude",
        "location_updated_at",
    )
    autocomplete_fields = ("assigned_to",)

    def save_model(self, request, obj, form, change):
        is_new = obj._state.adding
        super().save_model(request, obj, form, change)
        if is_new:
            send_order_notification(obj)

