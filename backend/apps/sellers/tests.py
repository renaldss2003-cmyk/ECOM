from datetime import timedelta
from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from .models import SellerProfile


class SellerRegistrationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.temp_media = TemporaryDirectory()
        self.settings_override = override_settings(MEDIA_ROOT=self.temp_media.name)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.addCleanup(self.temp_media.cleanup)

    def image_upload(self, name="logo.png"):
        stream = BytesIO()
        Image.new("RGB", (10, 10), "white").save(stream, format="PNG")
        return SimpleUploadedFile(
            name,
            stream.getvalue(),
            content_type="image/png",
        )

    def registration_data(self, **overrides):
        data = {
            "full_name": "Test Seller",
            "email": "seller@example.com",
            "mobile_number": "9876543210",
            "password": "StrongPass123!",
            "confirm_password": "StrongPass123!",
            "business_name": "Test Store",
            "business_type": "individual",
            "address": "12 Main Road",
            "city": "Chennai",
            "state": "Tamil Nadu",
            "postal_code": "600001",
        }
        data.update(overrides)
        return data

    def register(self, data):
        return self.client.post(
            reverse("sellers:register"),
            data,
            format="multipart",
        )

    def test_successful_registration_creates_hashed_user_and_pending_profile(self):
        response = self.register(
            self.registration_data(
                gst_number="29ABCDE1234F1Z5",
                business_logo=self.image_upload(),
                verification_status="approved",
            )
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["verification_status"], "pending")
        self.assertEqual(
            response.data["message"],
            "Registration submitted successfully. "
            "Your verification status is pending.",
        )
        self.assertNotIn("password", response.data)
        self.assertNotIn("gst_number", response.data)

        user = get_user_model().objects.get(email="seller@example.com")
        profile = SellerProfile.objects.get(user=user)
        self.assertTrue(user.check_password("StrongPass123!"))
        self.assertNotEqual(user.password, "StrongPass123!")
        self.assertEqual(profile.verification_status, "pending")
        self.assertEqual(profile.gst_number, "29ABCDE1234F1Z5")
        self.assertTrue(profile.business_logo.name)

    def test_duplicate_email_and_mobile_are_rejected(self):
        first_response = self.register(self.registration_data())
        self.assertEqual(first_response.status_code, 201)

        duplicate_email = self.register(
            self.registration_data(mobile_number="9876543211")
        )
        self.assertEqual(duplicate_email.status_code, 400)
        self.assertIn("email", duplicate_email.data)

        duplicate_mobile = self.register(
            self.registration_data(
                email="another@example.com",
                business_name="Another Store",
            )
        )
        self.assertEqual(duplicate_mobile.status_code, 400)
        self.assertIn("mobile_number", duplicate_mobile.data)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_invalid_password_gst_and_logo_do_not_create_accounts(self):
        password_response = self.register(
            self.registration_data(confirm_password="DifferentPass123!")
        )
        self.assertEqual(password_response.status_code, 400)
        self.assertIn("confirm_password", password_response.data)

        gst_response = self.register(
            self.registration_data(gst_number="not-a-gst-number")
        )
        self.assertEqual(gst_response.status_code, 400)
        self.assertIn("gst_number", gst_response.data)

        logo_response = self.register(
            self.registration_data(business_logo=self.image_upload("logo.exe"))
        )
        self.assertEqual(logo_response.status_code, 400)
        self.assertIn("business_logo", logo_response.data)

        malformed_logo_response = self.register(
            self.registration_data(
                business_logo=SimpleUploadedFile(
                    "logo.png",
                    b"not an image",
                    content_type="image/png",
                )
            )
        )
        self.assertEqual(malformed_logo_response.status_code, 400)
        self.assertIn("business_logo", malformed_logo_response.data)
        self.assertFalse(get_user_model().objects.exists())

    def test_duplicate_gst_number_is_rejected(self):
        first_response = self.register(
            self.registration_data(gst_number="29ABCDE1234F1Z5")
        )
        self.assertEqual(first_response.status_code, 201)

        duplicate_response = self.register(
            self.registration_data(
                email="another@example.com",
                mobile_number="9876543211",
                business_name="Another Store",
                gst_number="29ABCDE1234F1Z5",
            )
        )

        self.assertEqual(duplicate_response.status_code, 400)
        self.assertIn("gst_number", duplicate_response.data)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_availability_endpoint_checks_shared_user_accounts(self):
        get_user_model().objects.create_user(
            email="existing@example.com",
            mobile_number="9876543210",
            full_name="Existing Account",
            password="StrongPass123!",
        )

        response = self.client.get(
            reverse("sellers:check-availability"),
            {
                "email": "existing@example.com",
                "mobile_number": "9876543211",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["email_available"])
        self.assertTrue(response.data["mobile_number_available"])

    def test_admin_status_change_updates_status_timestamp(self):
        user = get_user_model().objects.create_user(
            email="seller@example.com",
            mobile_number="9876543210",
            full_name="Test Seller",
            password="StrongPass123!",
        )
        profile = SellerProfile.objects.create(
            user=user,
            business_name="Test Store",
            business_type=SellerProfile.BusinessType.INDIVIDUAL,
            address="12 Main Road",
            city="Chennai",
            state="Tamil Nadu",
            postal_code="600001",
        )
        previous_timestamp = timezone.now() - timedelta(seconds=1)
        profile.status_updated_at = previous_timestamp
        profile.save(update_fields=["status_updated_at"])

        profile.verification_status = SellerProfile.VerificationStatus.APPROVED
        profile.save(update_fields=["verification_status"])

        profile.refresh_from_db()
        self.assertEqual(profile.verification_status, "approved")
        self.assertGreater(profile.status_updated_at, previous_timestamp)
