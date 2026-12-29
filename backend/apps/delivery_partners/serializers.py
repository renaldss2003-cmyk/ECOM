import os
import re

from django.contrib.auth import authenticate, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.exceptions import ObjectDoesNotExist
from django.db import IntegrityError, transaction
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users.models import User

from .models import DeliveryOrder, DeliveryPartnerProfile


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


class DeliveryPartnerLoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        identifier = attrs["identifier"].strip()
        password = attrs["password"]

        if "@" in identifier:
            lookup = {"email": identifier.lower()}
        else:
            lookup = {"mobile_number": identifier}

        try:
            user = User.objects.select_related("delivery_partner_profile").get(
                **lookup
            )
            profile = user.delivery_partner_profile
        except (User.DoesNotExist, ObjectDoesNotExist) as exc:
            raise serializers.ValidationError(
                {"detail": "Invalid email/mobile number or password."}
            ) from exc

        authenticated_user = authenticate(
            request=self.context.get("request"),
            username=user.email,
            password=password,
        )
        if authenticated_user is None or not authenticated_user.is_active:
            raise serializers.ValidationError(
                {"detail": "Invalid email/mobile number or password."}
            )

        refresh = RefreshToken.for_user(authenticated_user)
        refresh["full_name"] = authenticated_user.full_name
        refresh["email"] = authenticated_user.email
        refresh["verification_status"] = (
            profile.verification_status
        )

        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": {
                "id": authenticated_user.id,
                "full_name": authenticated_user.full_name,
                "email": authenticated_user.email,
                "mobile_number": authenticated_user.mobile_number,
                "verification_status": (
                    profile.verification_status
                ),
            },
        }


class DeliveryPartnerProfileSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="user.id", read_only=True)
    full_name = serializers.CharField(source="user.full_name")
    email = serializers.EmailField(source="user.email")
    mobile_number = serializers.CharField(
        source="user.mobile_number",
        max_length=15,
    )
    profile_photo = serializers.ImageField(required=False, write_only=True)
    driving_license_document = serializers.FileField(
        required=False,
        write_only=True,
    )
    vehicle_rc_document = serializers.FileField(required=False, write_only=True)
    identity_proof_document = serializers.FileField(
        required=False,
        write_only=True,
    )

    class Meta:
        model = DeliveryPartnerProfile
        fields = (
            "id",
            "full_name",
            "email",
            "mobile_number",
            "address",
            "city",
            "state",
            "profile_photo",
            "has_profile_photo",
            "vehicle_type",
            "vehicle_registration_number",
            "driving_license_number",
            "driving_license_document",
            "has_driving_license_document",
            "vehicle_rc_document",
            "has_vehicle_rc_document",
            "identity_proof_document",
            "has_identity_proof_document",
            "verification_status",
            "is_available",
        )
        read_only_fields = ("id", "verification_status")

    has_profile_photo = serializers.BooleanField(
        source="profile_photo",
        read_only=True,
    )
    has_driving_license_document = serializers.BooleanField(
        source="driving_license_document",
        read_only=True,
    )
    has_vehicle_rc_document = serializers.BooleanField(
        source="vehicle_rc_document",
        read_only=True,
    )
    has_identity_proof_document = serializers.BooleanField(
        source="identity_proof_document",
        read_only=True,
    )

    def validate_full_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError(
                "Full name must contain at least 2 characters."
            )
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        user_id = self.instance.user_id if self.instance else None
        if User.objects.filter(email=value).exclude(pk=user_id).exists():
            raise serializers.ValidationError(
                "A user with this email already exists."
            )
        return value

    def validate_mobile_number(self, value):
        value = value.strip()
        if not MOBILE_NUMBER_PATTERN.fullmatch(value):
            raise serializers.ValidationError(
                "Mobile number must contain 10 to 15 digits."
            )
        user_id = self.instance.user_id if self.instance else None
        if User.objects.filter(mobile_number=value).exclude(pk=user_id).exists():
            raise serializers.ValidationError(
                "A user with this mobile number already exists."
            )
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
        user_data = attrs.get("user", {})
        for field in ("address", "city", "state"):
            if field in attrs:
                attrs[field] = attrs[field].strip()
        if "vehicle_registration_number" in attrs:
            attrs["vehicle_registration_number"] = attrs[
                "vehicle_registration_number"
            ].strip().upper()
        if "driving_license_number" in attrs:
            attrs["driving_license_number"] = attrs[
                "driving_license_number"
            ].strip().upper()

        updated_vehicle_type = attrs.get(
            "vehicle_type",
            self.instance.vehicle_type if self.instance else None,
        )
        if updated_vehicle_type and updated_vehicle_type != (
            DeliveryPartnerProfile.VehicleType.BICYCLE
        ):
            required_fields = (
                "vehicle_registration_number",
                "driving_license_number",
                "driving_license_document",
                "vehicle_rc_document",
            )
            missing = [
                field
                for field in required_fields
                if not attrs.get(
                    field,
                    getattr(self.instance, field, None) if self.instance else None,
                )
            ]
            if missing:
                raise serializers.ValidationError(
                    {
                        field: "This field is required for motorized vehicles."
                        for field in missing
                    }
                )

        sensitive_fields = (
            "full_name",
            "email",
            "mobile_number",
            "address",
            "city",
            "state",
            "profile_photo",
            "vehicle_type",
            "vehicle_registration_number",
            "driving_license_number",
            "driving_license_document",
            "vehicle_rc_document",
            "identity_proof_document",
        )
        sensitive_change = False
        if self.instance:
            for field in sensitive_fields:
                if field in user_data:
                    old_value = getattr(self.instance.user, field)
                    sensitive_change |= user_data[field] != old_value
                elif field in attrs:
                    sensitive_change |= attrs[field] != getattr(
                        self.instance,
                        field,
                    )

        resulting_status = (
            DeliveryPartnerProfile.VerificationStatus.PENDING
            if sensitive_change
            else (
                self.instance.verification_status
                if self.instance
                else DeliveryPartnerProfile.VerificationStatus.PENDING
            )
        )
        if attrs.get("is_available", False) and (
            resulting_status != DeliveryPartnerProfile.VerificationStatus.APPROVED
        ):
            raise serializers.ValidationError(
                {
                    "is_available": (
                        "Only approved delivery partners can be available."
                    )
                }
            )

        attrs["_sensitive_change"] = sensitive_change
        return attrs

    def update(self, instance, validated_data):
        sensitive_change = validated_data.pop("_sensitive_change", False)
        user_data = validated_data.pop("user", {})

        with transaction.atomic():
            for field, value in user_data.items():
                setattr(instance.user, field, value)
            if user_data:
                instance.user.save(update_fields=list(user_data))

            for field, value in validated_data.items():
                setattr(instance, field, value)

            if sensitive_change:
                instance.verification_status = (
                    DeliveryPartnerProfile.VerificationStatus.PENDING
                )
                instance.admin_notes = ""
                instance.is_available = False

            instance.save()

        return instance


class DeliveryOrderSerializer(serializers.ModelSerializer):
    latitude = serializers.DecimalField(
        source="last_location_latitude",
        max_digits=9,
        decimal_places=6,
        coerce_to_string=False,
        read_only=True,
    )
    longitude = serializers.DecimalField(
        source="last_location_longitude",
        max_digits=9,
        decimal_places=6,
        coerce_to_string=False,
        read_only=True,
    )

    class Meta:
        model = DeliveryOrder
        fields = (
            "id",
            "order_number",
            "recipient_name",
            "recipient_phone",
            "delivery_address",
            "status",
            "latitude",
            "longitude",
            "location_updated_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class PublicDeliveryOrderTrackingSerializer(serializers.ModelSerializer):
    latitude = serializers.DecimalField(
        source="last_location_latitude",
        max_digits=9,
        decimal_places=6,
        coerce_to_string=False,
        read_only=True,
    )
    longitude = serializers.DecimalField(
        source="last_location_longitude",
        max_digits=9,
        decimal_places=6,
        coerce_to_string=False,
        read_only=True,
    )

    class Meta:
        model = DeliveryOrder
        fields = (
            "order_number",
            "status",
            "latitude",
            "longitude",
            "location_updated_at",
            "updated_at",
        )
        read_only_fields = fields


class DeliveryOrderStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=(
            DeliveryOrder.Status.PICKED_UP,
            DeliveryOrder.Status.DELIVERED,
        )
    )

    def validate_status(self, value):
        allowed_transitions = {
            DeliveryOrder.Status.ASSIGNED: DeliveryOrder.Status.PICKED_UP,
            DeliveryOrder.Status.PICKED_UP: DeliveryOrder.Status.DELIVERED,
        }
        if allowed_transitions.get(self.instance.status) != value:
            raise serializers.ValidationError(
                "Orders must move from assigned to picked up, then delivered."
            )
        return value


class DeliveryOrderLocationSerializer(serializers.Serializer):
    latitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=-90,
        max_value=90,
    )
    longitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=-180,
        max_value=180,
    )

