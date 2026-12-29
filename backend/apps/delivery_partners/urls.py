from django.urls import path

from .views import (
    DeliveryPartnerAvailabilityView,
    DeliveryPartnerLoginView,
    DeliveryPartnerOrderLocationView,
    DeliveryPartnerOrderStatusView,
    DeliveryPartnerOrdersView,
    DeliveryPartnerProfileView,
    DeliveryPartnerRegistrationView,
    PublicDeliveryOrderTrackingView,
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
    path(
        "orders/",
        DeliveryPartnerOrdersView.as_view(),
        name="orders",
    ),
    path(
        "orders/<int:order_id>/status/",
        DeliveryPartnerOrderStatusView.as_view(),
        name="order-status",
    ),
    path(
        "orders/<int:order_id>/location/",
        DeliveryPartnerOrderLocationView.as_view(),
        name="order-location",
    ),
    path(
        "track/<str:tracking_token>/",
        PublicDeliveryOrderTrackingView.as_view(),
        name="order-tracking",
    ),
]
