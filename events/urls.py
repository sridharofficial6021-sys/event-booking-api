from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import BookingViewSet, EventViewSet, RegisterView, VenueViewSet

router = DefaultRouter()
router.register("venues", VenueViewSet)
router.register("events", EventViewSet, basename="event")
router.register("bookings", BookingViewSet, basename="booking")

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("", include(router.urls)),
]
