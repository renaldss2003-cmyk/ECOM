from django.conf import settings
from django.db import models
from django.utils import timezone


class SellerProfile(models.Model):
    class BusinessType(models.TextChoices):
        INDIVIDUAL = "individual", "Individual"
        PROPRIETORSHIP = "proprietorship", "Proprietorship"
        PARTNERSHIP = "partnership", "Partnership"
        LLP = "llp", "Limited liability partnership"
        PRIVATE_LIMITED = "private_limited", "Private limited"
        OTHER = "other", "Other"

    class VerificationStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="seller_profile",
    )
    business_name = models.CharField(max_length=150)
    business_type = models.CharField(max_length=30, choices=BusinessType.choices)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    gst_number = models.CharField(max_length=15, blank=True)
    business_logo = models.ImageField(
        upload_to="sellers/business_logos/%Y/%m/%d",
        blank=True,
    )
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    status_updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["gst_number"],
                condition=models.Q(gst_number__gt=""),
                name="unique_nonblank_seller_gst_number",
            ),
        ]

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
                update_fields = kwargs.get("update_fields")
                if update_fields is not None:
                    kwargs["update_fields"] = {*update_fields, "status_updated_at"}
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.business_name} ({self.verification_status})"
