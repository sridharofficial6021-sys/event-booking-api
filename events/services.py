"""Booking rules. Kept out of the views so they can be tested and reused (admin, scripts)."""

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Booking, Event


class BookingError(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def book_seats(user, event_id: int, seats: int) -> Booking:
    """Book seats safely even when many people book the last seats at the same moment.

    `select_for_update()` locks the event's row until this transaction ends, so a second booking for the same
    event waits here, then counts seats *after* the first one has committed. Without the lock, both could
    read "1 seat left" and both succeed: overselling.
    """
    if not 1 <= seats <= Booking.MAX_SEATS_PER_BOOKING:
        raise BookingError(f"You can book 1 to {Booking.MAX_SEATS_PER_BOOKING} seats at a time.")
    with transaction.atomic():
        try:
            event = Event.objects.select_for_update().get(pk=event_id)
        except Event.DoesNotExist:
            raise BookingError("Event not found.", 404) from None
        if event.starts_at <= timezone.now():
            raise BookingError("This event has already started.", 409)
        left = event.seats_left()
        if seats > left:
            raise BookingError(f"Only {left} seat(s) left." if left else "Sold out.", 409)
        try:
            with transaction.atomic():
                return Booking.objects.create(user=user, event=event, seats=seats)
        except IntegrityError:
            raise BookingError("You already have a booking for this event.", 409) from None


def cancel_booking(booking: Booking) -> Booking:
    if booking.status == Booking.Status.CANCELLED:
        raise BookingError("Booking is already cancelled.", 409)
    if booking.event.starts_at <= timezone.now():
        raise BookingError("Cannot cancel after the event has started.", 409)
    booking.status = Booking.Status.CANCELLED
    booking.save(update_fields=["status"])
    return booking
