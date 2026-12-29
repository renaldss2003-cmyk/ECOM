from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.users.models import User

from .models import DeliveryOrder
from .notifications import send_order_notification
from .serializers import (
    DeliveryPartnerAvailabilitySerializer,
    DeliveryPartnerLoginSerializer,
    DeliveryPartnerProfileSerializer,
    DeliveryPartnerRegistrationResponseSerializer,
    DeliveryPartnerRegistrationSerializer,
    DeliveryOrderLocationSerializer,
    DeliveryOrderSerializer,
    DeliveryOrderStatusSerializer,
    PublicDeliveryOrderTrackingSerializer,
)


class DeliveryPartnerRegistrationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = DeliveryPartnerRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = serializer.save()
        response_serializer = DeliveryPartnerRegistrationResponseSerializer(profile)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


class DeliveryPartnerAvailabilityView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        serializer = DeliveryPartnerAvailabilitySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data.get("email")
        mobile_number = serializer.validated_data.get("mobile_number")
        return Response(
            {
                "email_available": (
                    not User.objects.filter(email=email).exists()
                    if email
                    else None
                ),
                "mobile_number_available": (
                    not User.objects.filter(mobile_number=mobile_number).exists()
                    if mobile_number
                    else None
                ),
            }
        )


class DeliveryPartnerLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = DeliveryPartnerLoginSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data)


class DeliveryPartnerProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = request.user.delivery_partner_profile
        serializer = DeliveryPartnerProfileSerializer(
            profile,
            context={"request": request},
        )
        return Response(serializer.data)

    def patch(self, request):
        profile = request.user.delivery_partner_profile
        serializer = DeliveryPartnerProfileSerializer(
            profile,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        profile = serializer.save()
        return Response(
            DeliveryPartnerProfileSerializer(
                profile,
                context={"request": request},
            ).data
        )


class DeliveryPartnerOrdersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = DeliveryOrder.objects.filter(
            assigned_to__user=request.user
        )
        return Response(DeliveryOrderSerializer(orders, many=True).data)


class DeliveryPartnerOrderStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, order_id):
        with transaction.atomic():
            try:
                order = DeliveryOrder.objects.select_for_update().get(
                    pk=order_id,
                    assigned_to__user=request.user,
                )
            except DeliveryOrder.DoesNotExist:
                return Response(
                    {"detail": "Order not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            serializer = DeliveryOrderStatusSerializer(
                order,
                data=request.data,
            )
            serializer.is_valid(raise_exception=True)
            order.status = serializer.validated_data["status"]
            update_fields = ["status", "updated_at"]
            if order.status == DeliveryOrder.Status.DELIVERED:
                order.last_location_latitude = None
                order.last_location_longitude = None
                order.location_updated_at = None
                update_fields.extend(
                    (
                        "last_location_latitude",
                        "last_location_longitude",
                        "location_updated_at",
                    )
                )
            order.save(update_fields=update_fields)
            send_order_notification(order)

        return Response(DeliveryOrderSerializer(order).data)


class DeliveryPartnerOrderLocationView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, order_id):
        serializer = DeliveryOrderLocationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            try:
                order = DeliveryOrder.objects.select_for_update().get(
                    pk=order_id,
                    assigned_to__user=request.user,
                )
            except DeliveryOrder.DoesNotExist:
                return Response(
                    {"detail": "Order not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            if order.status != DeliveryOrder.Status.PICKED_UP:
                return Response(
                    {
                        "detail": (
                            "Location can only be shared for picked-up orders."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            order.last_location_latitude = serializer.validated_data["latitude"]
            order.last_location_longitude = serializer.validated_data["longitude"]
            order.location_updated_at = timezone.now()
            order.save(
                update_fields=(
                    "last_location_latitude",
                    "last_location_longitude",
                    "location_updated_at",
                    "updated_at",
                )
            )
        return Response(DeliveryOrderSerializer(order).data)


class PublicDeliveryOrderTrackingView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "order_tracking"

    def get(self, request, tracking_token):
        try:
            order = DeliveryOrder.objects.get(tracking_token=tracking_token)
        except DeliveryOrder.DoesNotExist:
            return Response(
                {"detail": "Tracking link not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        response = Response(PublicDeliveryOrderTrackingSerializer(order).data)
        response["Cache-Control"] = "no-store"
        response["Referrer-Policy"] = "no-referrer"
        return response

