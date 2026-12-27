from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.models import User

from .serializers import (
    DeliveryPartnerAvailabilitySerializer,
    DeliveryPartnerRegistrationResponseSerializer,
    DeliveryPartnerRegistrationSerializer,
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

