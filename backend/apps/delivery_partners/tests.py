from decimal import Decimal
from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.contrib import admin
from django.contrib.messages.storage.fallback import FallbackStorage
from django.contrib.sessions.middleware import SessionMiddleware
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core import mail
from django.core.exceptions import ValidationError
from django.test import RequestFactory
from django.test import TestCase, override_settings
from django.utils import timezone
from django.urls import reverse
from PIL import Image
from rest_framework.test import APIClient

from .models import DeliveryOrder, DeliveryPartnerProfile
from .admin import (
    DeliveryOrderAdmin,
    DeliveryPartnerProfileAdmin,
    approve_selected,
    reject_selected,
)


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


class DeliveryPartnerProfileManagementTests(TestCase):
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
        self.client.force_authenticate(self.user)
        self.profile_url = reverse("delivery_partners:profile")

    def test_partner_can_edit_profile_and_sensitive_changes_require_review(self):
        self.profile.verification_status = (
            DeliveryPartnerProfile.VerificationStatus.APPROVED
        )
        self.profile.is_available = True
        self.profile.admin_notes = "Reviewed"
        self.profile.save()

        response = self.client.patch(
            self.profile_url,
            {
                "full_name": "Updated Partner",
                "address": "34 New Road",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["full_name"], "Updated Partner")
        self.assertEqual(response.data["address"], "34 New Road")
        self.profile.refresh_from_db()
        self.user.refresh_from_db()
        self.assertEqual(self.user.full_name, "Updated Partner")
        self.assertEqual(
            self.profile.verification_status,
            DeliveryPartnerProfile.VerificationStatus.PENDING,
        )
        self.assertFalse(self.profile.is_available)
        self.assertEqual(self.profile.admin_notes, "")

    def test_only_approved_partners_can_set_availability(self):
        response = self.client.patch(
            self.profile_url,
            {"is_available": True},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("is_available", response.data)
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.is_available)

        self.profile.verification_status = (
            DeliveryPartnerProfile.VerificationStatus.APPROVED
        )
        self.profile.save()
        response = self.client.patch(
            self.profile_url,
            {"is_available": True},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["is_available"])

    def test_profile_update_rejects_another_partners_email(self):
        get_user_model().objects.create_user(
            email="other@example.com",
            mobile_number="9876543211",
            full_name="Other Partner",
            password="StrongPass123!",
        )

        response = self.client.patch(
            self.profile_url,
            {"email": "other@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.data)

    def test_profile_response_does_not_expose_document_paths(self):
        self.profile.identity_proof_document = "private/identity.pdf"
        self.profile.save()

        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["has_identity_proof_document"])
        self.assertNotIn("identity_proof_document", response.data)


class DeliveryPartnerVerificationWorkflowTests(TestCase):
    def setUp(self):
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
        self.model_admin = DeliveryPartnerProfileAdmin(
            DeliveryPartnerProfile,
            admin.site,
        )

    def admin_request(self):
        request = RequestFactory().get("/admin/")
        request.user = self.user
        middleware = SessionMiddleware(lambda request: None)
        middleware.process_request(request)
        request.session.save()
        request._messages = FallbackStorage(request)
        return request

    def test_rejection_requires_admin_notes(self):
        self.profile.verification_status = (
            DeliveryPartnerProfile.VerificationStatus.REJECTED
        )

        with self.assertRaises(ValidationError) as context:
            self.profile.clean()

        self.assertIn("admin_notes", context.exception.message_dict)

    def test_admin_can_approve_selected_partner(self):
        previous_timestamp = self.profile.status_updated_at

        approve_selected(
            self.model_admin,
            self.admin_request(),
            DeliveryPartnerProfile.objects.filter(pk=self.profile.pk),
        )

        self.profile.refresh_from_db()
        self.assertEqual(
            self.profile.verification_status,
            DeliveryPartnerProfile.VerificationStatus.APPROVED,
        )
        self.assertGreater(
            self.profile.status_updated_at,
            previous_timestamp,
        )

    def test_admin_can_reject_selected_partner_with_default_notes(self):
        reject_selected(
            self.model_admin,
            self.admin_request(),
            DeliveryPartnerProfile.objects.filter(pk=self.profile.pk),
        )

        self.profile.refresh_from_db()
        self.assertEqual(
            self.profile.verification_status,
            DeliveryPartnerProfile.VerificationStatus.REJECTED,
        )
        self.assertEqual(self.profile.admin_notes, "Rejected by administrator.")


class DeliveryPartnerOrdersTests(TestCase):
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
            verification_status=DeliveryPartnerProfile.VerificationStatus.APPROVED,
            is_available=True,
        )
        self.client.force_authenticate(self.user)
        self.order = DeliveryOrder.objects.create(
            order_number="ORDER-1001",
            recipient_name="Customer",
            recipient_email="customer@example.com",
            recipient_phone="9876543211",
            delivery_address="45 Market Road",
            assigned_to=self.profile,
        )

    def test_customer_can_track_with_token_without_receiving_private_order_data(self):
        self.client.force_authenticate(user=None)
        self.order.status = DeliveryOrder.Status.PICKED_UP
        self.order.last_location_latitude = Decimal("13.082700")
        self.order.last_location_longitude = Decimal("80.270700")
        self.order.location_updated_at = timezone.now()
        self.order.save(
            update_fields=(
                "status",
                "last_location_latitude",
                "last_location_longitude",
                "location_updated_at",
            )
        )

        response = self.client.get(
            reverse(
                "delivery_partners:order-tracking",
                args=(self.order.tracking_token,),
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["order_number"], "ORDER-1001")
        self.assertEqual(response.data["status"], "picked_up")
        self.assertEqual(response.data["latitude"], Decimal("13.082700"))
        self.assertEqual(response.data["longitude"], Decimal("80.270700"))
        self.assertNotIn("recipient_name", response.data)
        self.assertNotIn("recipient_email", response.data)
        self.assertNotIn("recipient_phone", response.data)
        self.assertNotIn("delivery_address", response.data)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertEqual(response["Referrer-Policy"], "no-referrer")

    def test_tracking_returns_not_found_for_unknown_token(self):
        response = self.client.get(
            reverse("delivery_partners:order-tracking", args=("unknown-token",))
        )

        self.assertEqual(response.status_code, 404)

    def test_partner_lists_only_assigned_orders(self):
        other_user = get_user_model().objects.create_user(
            email="other@example.com",
            mobile_number="9876543212",
            full_name="Other Partner",
            password="StrongPass123!",
        )
        other_profile = DeliveryPartnerProfile.objects.create(
            user=other_user,
            address="Other Road",
            city="Chennai",
            state="Tamil Nadu",
            profile_photo="",
            vehicle_type=DeliveryPartnerProfile.VehicleType.BICYCLE,
            identity_proof_document="",
            verification_status=DeliveryPartnerProfile.VerificationStatus.APPROVED,
            is_available=True,
        )
        DeliveryOrder.objects.create(
            order_number="ORDER-1002",
            recipient_name="Other Customer",
            recipient_email="other-customer@example.com",
            recipient_phone="9876543213",
            delivery_address="Other Address",
            assigned_to=other_profile,
        )

        response = self.client.get(reverse("delivery_partners:orders"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["order_number"], "ORDER-1001")
        self.assertNotIn("recipient_email", response.data[0])

    def test_partner_can_advance_order_through_valid_statuses(self):
        status_url = reverse(
            "delivery_partners:order-status",
            args=(self.order.pk,),
        )

        response = self.client.patch(status_url, {"status": "picked_up"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "picked_up")

        self.order.last_location_latitude = "13.082700"
        self.order.last_location_longitude = "80.270700"
        self.order.location_updated_at = timezone.now()
        self.order.save(
            update_fields=(
                "last_location_latitude",
                "last_location_longitude",
                "location_updated_at",
            )
        )
        response = self.client.patch(status_url, {"status": "delivered"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "delivered")
        self.assertIsNone(response.data["latitude"])
        self.assertIsNone(response.data["longitude"])
        self.assertIsNone(response.data["location_updated_at"])

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        FRONTEND_BASE_URL="https://shop.example",
    )
    def test_status_changes_email_tracking_link_without_private_address(self):
        status_url = reverse(
            "delivery_partners:order-status",
            args=(self.order.pk,),
        )

        response = self.client.patch(status_url, {"status": "picked_up"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("picked up", mail.outbox[0].subject.lower())
        self.assertIn(
            f"https://shop.example/track/{self.order.tracking_token}",
            mail.outbox[0].body,
        )
        self.assertNotIn(self.order.delivery_address, mail.outbox[0].body)

        response = self.client.patch(status_url, {"status": "delivered"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn("delivered", mail.outbox[1].subject.lower())

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        FRONTEND_BASE_URL="https://shop.example",
    )
    def test_admin_order_creation_emails_tracking_link(self):
        order = DeliveryOrder(
            order_number="ORDER-1004",
            recipient_name="New Customer",
            recipient_email="new-customer@example.com",
            recipient_phone="9876543214",
            delivery_address="Private Address",
            assigned_to=self.profile,
        )
        request = RequestFactory().post("/admin/")
        model_admin = DeliveryOrderAdmin(DeliveryOrder, admin.site)

        model_admin.save_model(request, order, form=None, change=False)

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["new-customer@example.com"])
        self.assertIn(
            f"https://shop.example/track/{order.tracking_token}",
            mail.outbox[0].body,
        )

    def test_partner_can_share_location_only_for_picked_up_order(self):
        location_url = reverse(
            "delivery_partners:order-location",
            args=(self.order.pk,),
        )
        response = self.client.patch(
            location_url,
            {"latitude": 13.0827, "longitude": 80.2707},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("picked-up", response.data["detail"])

        self.order.status = DeliveryOrder.Status.PICKED_UP
        self.order.save(update_fields=("status",))
        response = self.client.patch(
            location_url,
            {"latitude": 13.0827, "longitude": 80.2707},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["latitude"], Decimal("13.082700"))
        self.assertEqual(response.data["longitude"], Decimal("80.270700"))
        self.assertIsNotNone(response.data["location_updated_at"])

    def test_partner_cannot_share_invalid_or_another_partners_location(self):
        self.order.status = DeliveryOrder.Status.PICKED_UP
        self.order.save(update_fields=("status",))
        location_url = reverse(
            "delivery_partners:order-location",
            args=(self.order.pk,),
        )
        response = self.client.patch(
            location_url,
            {"latitude": 91, "longitude": 181},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("latitude", response.data)
        self.assertIn("longitude", response.data)

        other_user = get_user_model().objects.create_user(
            email="other@example.com",
            mobile_number="9876543212",
            full_name="Other Partner",
            password="StrongPass123!",
        )
        self.client.force_authenticate(other_user)
        response = self.client.patch(
            location_url,
            {"latitude": 13.0827, "longitude": 80.2707},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_partner_cannot_skip_status_or_update_another_partners_order(self):
        status_url = reverse(
            "delivery_partners:order-status",
            args=(self.order.pk,),
        )

        response = self.client.patch(status_url, {"status": "delivered"})
        self.assertEqual(response.status_code, 400)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, DeliveryOrder.Status.ASSIGNED)

        other_user = get_user_model().objects.create_user(
            email="other@example.com",
            mobile_number="9876543212",
            full_name="Other Partner",
            password="StrongPass123!",
        )
        self.client.force_authenticate(other_user)
        response = self.client.patch(status_url, {"status": "picked_up"})
        self.assertEqual(response.status_code, 404)

    def test_order_assignment_requires_approved_available_partner(self):
        self.profile.is_available = False
        order = DeliveryOrder(
            order_number="ORDER-1003",
            recipient_name="Customer",
            recipient_email="customer@example.com",
            recipient_phone="9876543211",
            delivery_address="45 Market Road",
            assigned_to=self.profile,
        )

        with self.assertRaises(ValidationError) as context:
            order.clean()

        self.assertIn("assigned_to", context.exception.message_dict)

