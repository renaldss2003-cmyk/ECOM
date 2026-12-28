from django.urls import path

from .views import (
    DeliveryPartnerAvailabilityView,
    DeliveryPartnerLoginView,
    DeliveryPartnerProfileView,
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
    path(
        "login/",
        DeliveryPartnerLoginView.as_view(),
        name="login",
    ),
    path(
        "profile/",
        DeliveryPartnerProfileView.as_view(),
        name="profile",
    ),
]
