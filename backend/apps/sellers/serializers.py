import os
import re

from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers

from apps.users.models import User

from .models import SellerProfile


MAX_BUSINESS_LOGO_SIZE = 5 * 1024 * 1024
BUSINESS_LOGO_EXTENSIONS = {".jpg", ".jpeg", ".png"}
MOBILE_NUMBER_PATTERN = re.compile(r"^[0-9]{10,15}$")
GST_NUMBER_PATTERN = re.compile(
    r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$"
)


class SellerRegistrationSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField(max_length=254)
    mobile_number = serializers.CharField(max_length=15)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )
    business_name = serializers.CharField(max_length=150)
    business_type = serializers.ChoiceField(choices=SellerProfile.BusinessType.choices)
    address = serializers.CharField()
    city = serializers.CharField(max_length=100)
    state = serializers.CharField(max_length=100)
    postal_code = serializers.CharField(max_length=20)
    gst_number = serializers.CharField(
        max_length=15,
        required=False,
        allow_blank=True,
        default="",
    )
    business_logo = serializers.ImageField(required=False, allow_null=True)

    def validate_full_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError(
                "Full name must contain at least 2 characters."
            )
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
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
                "An account with this mobile number already exists."
            )
        return value

    def validate_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value

    def validate_gst_number(self, value):
        value = value.strip().upper()
        if value and not GST_NUMBER_PATTERN.fullmatch(value):
            raise serializers.ValidationError("Enter a valid 15-character GST number.")
        if value and SellerProfile.objects.filter(gst_number__iexact=value).exists():
            raise serializers.ValidationError(
                "A seller with this GST number is already registered."
            )
        return value

    def validate_business_logo(self, value):
        extension = os.path.splitext(value.name)[1].lower()
        if extension not in BUSINESS_LOGO_EXTENSIONS:
            raise serializers.ValidationError(
                "Business logo must be a JPG, JPEG, or PNG image."
            )
        if value.size > MAX_BUSINESS_LOGO_SIZE:
            raise serializers.ValidationError(
                "Business logo must be no larger than 5 MB."
            )
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "Passwords do not match."}
            )

        for field in (
            "business_name",
            "address",
            "city",
            "state",
            "postal_code",
        ):
            attrs[field] = attrs[field].strip()
            if not attrs[field]:
                raise serializers.ValidationError(
                    {field: "This field may not be blank."}
                )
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
                return SellerProfile.objects.create(user=user, **validated_data)
        except IntegrityError as exc:
            raise serializers.ValidationError(
                {
                    "detail": (
                        "Registration conflicts with an existing account or "
                        "GST registration."
                    )
                }
            ) from exc


class SellerRegistrationResponseSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="user.id", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    mobile_number = serializers.CharField(
        source="user.mobile_number",
        read_only=True,
    )
    message = serializers.SerializerMethodField()

    class Meta:
        model = SellerProfile
        fields = (
            "id",
            "full_name",
            "email",
            "mobile_number",
            "verification_status",
            "message",
        )

    def get_message(self, obj):
        verification_status = obj.get_verification_status_display().lower()
        return (
            "Registration submitted successfully. "
            f"Your verification status is {verification_status}."
        )


class SellerAvailabilitySerializer(serializers.Serializer):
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
