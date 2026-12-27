from django.urls import path

from .views import (
    DeliveryPartnerAvailabilityView,
    DeliveryPartnerRegistrationView,
)


app_name = "delivery_partners"

urlpatterns = [
    path(
        "register/",
        DeliveryPartnerRegistrationView.as_view(),
        name="register",
    ),
    path(
        "check-availability/",
        DeliveryPartnerAvailabilityView.as_view(),
        name="check-availability",
    ),
]
