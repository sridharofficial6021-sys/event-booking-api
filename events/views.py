from django.db.models import Q, Sum
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .filters import EventFilter
from .models import Booking, Event, Venue
from .permissions import IsStaffOrReadOnly
from .serializers import (
    BookingCreateSerializer,
    BookingSerializer,
    EventSerializer,
    RegisterSerializer,
    VenueSerializer,
)
from .services import BookingError, book_seats, cancel_booking


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class VenueViewSet(viewsets.ModelViewSet):
    queryset = Venue.objects.all().order_by("name")
    serializer_class = VenueSerializer
    permission_classes = [IsStaffOrReadOnly]


class EventViewSet(viewsets.ModelViewSet):
    serializer_class = EventSerializer
    permission_classes = [IsStaffOrReadOnly]
    filterset_class = EventFilter
    search_fields = ["title", "description", "venue__name"]
    ordering_fields = ["starts_at", "price"]

    def get_queryset(self):
        # select_related: venue in the same query; annotate: booked seats in the same query (no N+1).
        return (Event.objects.select_related("venue")
                .annotate(booked=Sum("bookings__seats", filter=Q(bookings__status=Booking.Status.CONFIRMED)))
                .order_by("starts_at"))


class BookingViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                     viewsets.GenericViewSet):
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status"]

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).select_related("event")

    def get_serializer_class(self):
        return BookingCreateSerializer if self.action == "create" else BookingSerializer

    def create(self, request, *args, **kwargs):
        body = BookingCreateSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        try:
            booking = book_seats(request.user, body.validated_data["event"], body.validated_data["seats"])
        except BookingError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        try:
            booking = cancel_booking(self.get_object())
        except BookingError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response(BookingSerializer(booking).data)
