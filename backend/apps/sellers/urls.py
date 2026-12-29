from django.urls import path

from .views import SellerAvailabilityView, SellerRegistrationView


app_name = "sellers"

urlpatterns = [
    path("register/", SellerRegistrationView.as_view(), name="register"),
    path(
        "check-availability/",
        SellerAvailabilityView.as_view(),
        name="check-availability",
    ),
]
