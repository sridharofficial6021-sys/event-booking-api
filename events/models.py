from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q, Sum


class Venue(models.Model):
    name = models.CharField(max_length=120)
    city = models.CharField(max_length=60, db_index=True)
    address = models.CharField(max_length=255, blank=True)

    def __str__(self) -> str:
        return f"{self.name}, {self.city}"


class Event(models.Model):
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    venue = models.ForeignKey(Venue, on_delete=models.PROTECT, related_name="events")
    starts_at = models.DateTimeField(db_index=True)
    total_seats = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["starts_at"]

    def __str__(self) -> str:
        return self.title

    def seats_booked(self) -> int:
        return self.bookings.filter(status=Booking.Status.CONFIRMED).aggregate(n=Sum("seats"))["n"] or 0

    def seats_left(self) -> int:
        return self.total_seats - self.seats_booked()


class Booking(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "confirmed"
        CANCELLED = "cancelled"

    MAX_SEATS_PER_BOOKING = 4

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings")
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="bookings")
    seats = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.CONFIRMED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            # A user holds at most one confirmed booking per event (they can change the seat count instead).
            models.UniqueConstraint(fields=["user", "event"], condition=Q(status="confirmed"),
                                    name="one_confirmed_booking_per_user_event"),
            models.CheckConstraint(condition=Q(seats__gte=1), name="booking_seats_positive"),
        ]

    def __str__(self) -> str:
        return f"{self.user} – {self.event} ({self.seats})"
