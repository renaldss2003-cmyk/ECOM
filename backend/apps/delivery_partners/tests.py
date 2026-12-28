from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.test import APIClient

from .models import DeliveryPartnerProfile


class DeliveryPartnerRegistrationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.temp_media = TemporaryDirectory()
        self.settings_override = override_settings(MEDIA_ROOT=self.temp_media.name)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.addCleanup(self.temp_media.cleanup)

    def image_upload(self, name="profile.png"):
        stream = BytesIO()
        Image.new("RGB", (10, 10), "white").save(stream, format="PNG")
        return SimpleUploadedFile(
            name,
            stream.getvalue(),
            content_type="image/png",
        )

    def document_upload(self, name="document.pdf"):
        return SimpleUploadedFile(
            name,
            b"%PDF-1.4 test document",
            content_type="application/pdf",
        )

    def registration_data(self, **overrides):
        data = {
            "full_name": "Test Partner",
            "email": "partner@example.com",
            "mobile_number": "9876543210",
            "password": "StrongPass123!",
            "confirm_password": "StrongPass123!",
            "address": "12 Main Road",
            "city": "Chennai",
            "state": "Tamil Nadu",
            "profile_photo": self.image_upload(),
            "vehicle_type": "bike",
            "vehicle_registration_number": "TN01AB1234",
            "driving_license_number": "DL123456",
            "driving_license_document": self.document_upload("license.pdf"),
            "vehicle_rc_document": self.document_upload("rc.pdf"),
            "identity_proof_document": self.document_upload("identity.pdf"),
        }
        for field, value in overrides.items():
            if value is None:
                data.pop(field, None)
            else:
                data[field] = value
        return data

    def test_successful_registration_creates_hashed_user_and_pending_profile(self):
        response = self.client.post(
            reverse("delivery_partners:register"),
            self.registration_data(),
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["verification_status"], "pending")
        self.assertNotIn("password", response.data)

        user_model = get_user_model()
        user = user_model.objects.get(email="partner@example.com")
        profile = DeliveryPartnerProfile.objects.get(user=user)
        self.assertTrue(user.check_password("StrongPass123!"))
        self.assertNotEqual(user.password, "StrongPass123!")
        self.assertEqual(profile.verification_status, "pending")
        self.assertTrue(profile.profile_photo.name)
        self.assertTrue(profile.identity_proof_document.name)

    def test_bicycle_registration_does_not_require_motorized_vehicle_fields(self):
        response = self.client.post(
            reverse("delivery_partners:register"),
            self.registration_data(
                vehicle_type="bicycle",
                vehicle_registration_number="",
                driving_license_number="",
                driving_license_document=None,
                vehicle_rc_document=None,
            ),
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)
        profile = DeliveryPartnerProfile.objects.get(
            user__email="partner@example.com"
        )
        self.assertEqual(profile.vehicle_type, "bicycle")

    def test_motorized_registration_requires_vehicle_and_license_fields(self):
        response = self.client.post(
            reverse("delivery_partners:register"),
            self.registration_data(
                vehicle_registration_number="",
                driving_license_number="",
                driving_license_document=None,
                vehicle_rc_document=None,
            ),
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("vehicle_registration_number", response.data)
        self.assertIn("driving_license_number", response.data)
        self.assertIn("driving_license_document", response.data)
        self.assertIn("vehicle_rc_document", response.data)
        self.assertFalse(get_user_model().objects.exists())

    def test_duplicate_email_returns_field_error(self):
        first_response = self.client.post(
            reverse("delivery_partners:register"),
            self.registration_data(),
            format="multipart",
        )
        self.assertEqual(first_response.status_code, 201)

        second_response = self.client.post(
            reverse("delivery_partners:register"),
            self.registration_data(
                mobile_number="9876543211",
                vehicle_registration_number="TN01AB1235",
                driving_license_number="DL123457",
            ),
            format="multipart",
        )

        self.assertEqual(second_response.status_code, 400)
        self.assertIn("email", second_response.data)

    def test_password_mismatch_returns_field_error(self):
        response = self.client.post(
            reverse("delivery_partners:register"),
            self.registration_data(confirm_password="DifferentPass123!"),
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("confirm_password", response.data)

    def test_invalid_file_extension_returns_field_error(self):
        response = self.client.post(
            reverse("delivery_partners:register"),
            self.registration_data(
                identity_proof_document=SimpleUploadedFile(
                    "identity.exe",
                    b"not a document",
                    content_type="application/octet-stream",
                )
            ),
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("identity_proof_document", response.data)

    def test_availability_endpoint_checks_email_and_mobile(self):
        get_user_model().objects.create_user(
            email="existing@example.com",
            mobile_number="9876543210",
            full_name="Existing Partner",
            password="StrongPass123!",
        )

        response = self.client.get(
            reverse("delivery_partners:check-availability"),
            {
                "email": "existing@example.com",
                "mobile_number": "9876543211",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["email_available"])
        self.assertTrue(response.data["mobile_number_available"])


class DeliveryPartnerAuthenticationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="partner@example.com",
            mobile_number="9876543210",
            full_name="Test Partner",
            password="StrongPass123!",
        )
        self.profile = DeliveryPartnerProfile.objects.create(
            user=self.user,
            address="12 Main Road",
            city="Chennai",
            state="Tamil Nadu",
            profile_photo="",
            vehicle_type=DeliveryPartnerProfile.VehicleType.BICYCLE,
            identity_proof_document="",
        )

    def test_login_with_email_returns_tokens_and_partner_profile(self):
        response = self.client.post(
            reverse("delivery_partners:login"),
            {
                "identifier": "partner@example.com",
                "password": "StrongPass123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["email"], "partner@example.com")
        self.assertEqual(response.data["user"]["verification_status"], "pending")

    def test_login_with_mobile_number_returns_access_token(self):
        response = self.client.post(
            reverse("delivery_partners:login"),
            {
                "identifier": "9876543210",
                "password": "StrongPass123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)

    def test_login_rejects_invalid_password(self):
        response = self.client.post(
            reverse("delivery_partners:login"),
            {
                "identifier": "partner@example.com",
                "password": "WrongPassword123!",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("detail", response.data)

    def test_profile_endpoint_requires_valid_jwt(self):
        login_response = self.client.post(
            reverse("delivery_partners:login"),
            {
                "identifier": "partner@example.com",
                "password": "StrongPass123!",
            },
        )
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {login_response.data['access']}"
        )

        response = self.client.get(reverse("delivery_partners:profile"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["email"], "partner@example.com")
        self.assertEqual(response.data["verification_status"], "pending")

    def test_login_rejects_user_without_delivery_partner_profile(self):
        get_user_model().objects.create_user(
            email="customer@example.com",
            mobile_number="9876543211",
            full_name="Customer",
            password="StrongPass123!",
        )

        response = self.client.post(
            reverse("delivery_partners:login"),
            {
                "identifier": "customer@example.com",
                "password": "StrongPass123!",
            },
        )

        self.assertEqual(response.status_code, 400)

