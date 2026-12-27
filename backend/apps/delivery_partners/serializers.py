import os
import re

from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers

from apps.users.models import User

from .models import DeliveryPartnerProfile


MAX_PROFILE_PHOTO_SIZE = 5 * 1024 * 1024
MAX_DOCUMENT_SIZE = 10 * 1024 * 1024
PROFILE_PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png"}
DOCUMENT_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}
MOBILE_NUMBER_PATTERN = re.compile(r"^[0-9]{10,15}$")


def validate_uploaded_file(file, allowed_extensions, max_size, label):
    extension = os.path.splitext(file.name)[1].lower()
    if extension not in allowed_extensions:
        raise serializers.ValidationError(
            f"{label} must use one of these formats: "
            f"{', '.join(sorted(allowed_extensions))}."
        )
    if file.size > max_size:
        raise serializers.ValidationError(
            f"{label} must be smaller than {max_size // (1024 * 1024)} MB."
        )
    return file


class DeliveryPartnerRegistrationSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField(max_length=254)
    mobile_number = serializers.CharField(max_length=15)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )
    address = serializers.CharField()
    city = serializers.CharField(max_length=100)
    state = serializers.CharField(max_length=100)
    profile_photo = serializers.ImageField()
    vehicle_type = serializers.ChoiceField(
        choices=DeliveryPartnerProfile.VehicleType.choices
    )
    vehicle_registration_number = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
        default="",
    )
    driving_license_number = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
        default="",
    )
    driving_license_document = serializers.FileField(
        required=False,
        allow_null=True,
    )
    vehicle_rc_document = serializers.FileField(
        required=False,
        allow_null=True,
    )
    identity_proof_document = serializers.FileField()

    def validate_full_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError(
                "Full name must contain at least 2 characters."
            )
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                "A delivery partner with this email already exists."
            )
        return value

    def validate_mobile_number(self, value):
        value = value.strip()
        if not MOBILE_NUMBER_PATTERN.fullmatch(value):
            raise serializers.ValidationError(
                "Mobile number must contain 10 to 15 digits."
            )
        if User.objects.filter(mobile_number=value).exists():
            raise serializers.ValidationError(
                "A delivery partner with this mobile number already exists."
            )
        return value

    def validate_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value

    def validate_profile_photo(self, value):
        return validate_uploaded_file(
            value,
            PROFILE_PHOTO_EXTENSIONS,
            MAX_PROFILE_PHOTO_SIZE,
            "Profile photo",
        )

    def validate_driving_license_document(self, value):
        return validate_uploaded_file(
            value,
            DOCUMENT_EXTENSIONS,
            MAX_DOCUMENT_SIZE,
            "Driving licence document",
        )

    def validate_vehicle_rc_document(self, value):
        return validate_uploaded_file(
            value,
            DOCUMENT_EXTENSIONS,
            MAX_DOCUMENT_SIZE,
            "Vehicle RC document",
        )

    def validate_identity_proof_document(self, value):
        return validate_uploaded_file(
            value,
            DOCUMENT_EXTENSIONS,
            MAX_DOCUMENT_SIZE,
            "Identity proof document",
        )

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "Passwords do not match."}
            )

        if attrs["vehicle_type"] != DeliveryPartnerProfile.VehicleType.BICYCLE:
            missing = []
            for field in (
                "vehicle_registration_number",
                "driving_license_number",
                "driving_license_document",
                "vehicle_rc_document",
            ):
                if not attrs.get(field):
                    missing.append(field)
            if missing:
                raise serializers.ValidationError(
                    {
                        field: "This field is required for motorized vehicles."
                        for field in missing
                    }
                )

        attrs["vehicle_registration_number"] = attrs.get(
            "vehicle_registration_number", ""
        ).strip().upper()
        attrs["driving_license_number"] = attrs.get(
            "driving_license_number", ""
        ).strip().upper()
        attrs["address"] = attrs["address"].strip()
        attrs["city"] = attrs["city"].strip()
        attrs["state"] = attrs["state"].strip()
        return attrs

    def create(self, validated_data):
        validated_data.pop("confirm_password")
        password = validated_data.pop("password")

        user_fields = {
            "email": validated_data.pop("email"),
            "mobile_number": validated_data.pop("mobile_number"),
            "full_name": validated_data.pop("full_name"),
        }

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    password=password,
                    **user_fields,
                )
                profile = DeliveryPartnerProfile.objects.create(
                    user=user,
                    **validated_data,
                )
        except IntegrityError as exc:
            raise serializers.ValidationError(
                {
                    "detail": (
                        "Registration conflicts with an existing account or "
                        "vehicle record."
                    )
                }
            ) from exc

        return profile


class DeliveryPartnerRegistrationResponseSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="user.id", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    mobile_number = serializers.CharField(
        source="user.mobile_number",
        read_only=True,
    )
    message = serializers.SerializerMethodField()

    class Meta:
        model = DeliveryPartnerProfile
        fields = (
            "id",
            "full_name",
            "email",
            "mobile_number",
            "verification_status",
            "message",
        )

    def get_message(self, obj):
        return (
            "Registration submitted successfully. "
            "Your account is pending verification."
        )


class DeliveryPartnerAvailabilitySerializer(serializers.Serializer):
    email = serializers.EmailField(required=False)
    mobile_number = serializers.CharField(required=False, max_length=15)

    def validate_email(self, value):
        return value.strip().lower()

    def validate_mobile_number(self, value):
        value = value.strip()
        if not MOBILE_NUMBER_PATTERN.fullmatch(value):
            raise serializers.ValidationError(
                "Mobile number must contain 10 to 15 digits."
            )
        return value

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                "Provide either email or mobile_number."
            )
        return attrs

