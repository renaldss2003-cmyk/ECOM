import secrets

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def generate_tracking_token():
    return secrets.token_urlsafe(32)


class DeliveryPartnerProfile(models.Model):
    class VehicleType(models.TextChoices):
        BIKE = "bike", "Bike"
        SCOOTER = "scooter", "Scooter"
        BICYCLE = "bicycle", "Bicycle"
        AUTO = "auto", "Auto"
        OTHER = "other", "Other"

    class VerificationStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="delivery_partner_profile",
    )
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    profile_photo = models.ImageField(
        upload_to="delivery_partners/profile_photos/%Y/%m/%d"
    )
    vehicle_type = models.CharField(
        max_length=20,
        choices=VehicleType.choices,
    )
    vehicle_registration_number = models.CharField(max_length=50, blank=True)
    driving_license_number = models.CharField(max_length=50, blank=True)
    driving_license_document = models.FileField(
        upload_to="delivery_partners/driving_license/%Y/%m/%d",
        blank=True,
    )
    vehicle_rc_document = models.FileField(
        upload_to="delivery_partners/vehicle_rc/%Y/%m/%d",
        blank=True,
    )
    identity_proof_document = models.FileField(
        upload_to="delivery_partners/identity_proof/%Y/%m/%d"
    )
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )
    is_available = models.BooleanField(default=False)
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    status_updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["vehicle_registration_number"],
                condition=models.Q(vehicle_registration_number__gt=""),
                name="unique_vehicle_registration_number",
            ),
            models.UniqueConstraint(
                fields=["driving_license_number"],
                condition=models.Q(driving_license_number__gt=""),
                name="unique_driving_license_number",
            ),
        ]

    def clean(self):
        super().clean()
        if (
            self.verification_status == self.VerificationStatus.REJECTED
            and not self.admin_notes.strip()
        ):
            raise ValidationError(
                {"admin_notes": "Admin notes are required when rejecting a partner."}
            )

        if self.vehicle_type != self.VehicleType.BICYCLE:
            required_fields = {
                "vehicle_registration_number": "Vehicle registration number",
                "driving_license_number": "Driving licence number",
                "driving_license_document": "Driving licence document",
                "vehicle_rc_document": "Vehicle RC document",
            }
            for field, label in required_fields.items():
                if not getattr(self, field):
                    raise ValidationError({field: f"{label} is required."})

    def save(self, *args, **kwargs):
        if self.pk:
            previous_status = (
                type(self)
                .objects.filter(pk=self.pk)
                .values_list("verification_status", flat=True)
                .first()
            )
            if previous_status != self.verification_status:
                self.status_updated_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.full_name} ({self.verification_status})"


class DeliveryOrder(models.Model):
    class Status(models.TextChoices):
        ASSIGNED = "assigned", "Assigned"
        PICKED_UP = "picked_up", "Picked up"
        DELIVERED = "delivered", "Delivered"

    order_number = models.CharField(max_length=50, unique=True)
    tracking_token = models.CharField(
        max_length=43,
        unique=True,
        default=generate_tracking_token,
        editable=False,
    )
    recipient_name = models.CharField(max_length=150)
    recipient_email = models.EmailField(max_length=254)
    recipient_phone = models.CharField(max_length=15)
    delivery_address = models.TextField()
    assigned_to = models.ForeignKey(
        DeliveryPartnerProfile,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ASSIGNED,
    )
    last_location_latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    last_location_longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    location_updated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def clean(self):
        super().clean()
        if self.assigned_to_id:
            partner = self.assigned_to
            if (
                partner.verification_status
                != DeliveryPartnerProfile.VerificationStatus.APPROVED
            ):
                raise ValidationError(
                    {
                        "assigned_to": (
                            "Orders can only be assigned to approved partners."
                        )
                    }
                )
            if not partner.is_available:
                raise ValidationError(
                    {
                        "assigned_to": (
                            "Orders can only be assigned to available partners."
                        )
                    }
                )

    def __str__(self):
        return self.order_number

