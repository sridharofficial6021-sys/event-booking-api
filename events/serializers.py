from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Booking, Event, Venue

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class VenueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Venue
        fields = ["id", "name", "city", "address"]


class EventSerializer(serializers.ModelSerializer):
    venue = VenueSerializer(read_only=True)
    venue_id = serializers.PrimaryKeyRelatedField(queryset=Venue.objects.all(), source="venue", write_only=True)
    seats_left = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = ["id", "title", "description", "venue", "venue_id", "starts_at", "total_seats", "price",
                  "seats_left"]

    def get_seats_left(self, obj: Event) -> int:
        # Uses the annotated value from the list query when present (avoids one query per event).
        if hasattr(obj, "booked"):
            return obj.total_seats - (obj.booked or 0)
        return obj.seats_left()


class BookingCreateSerializer(serializers.Serializer):
    event = serializers.IntegerField()
    seats = serializers.IntegerField(min_value=1, max_value=Booking.MAX_SEATS_PER_BOOKING)


class BookingSerializer(serializers.ModelSerializer):
    event_title = serializers.CharField(source="event.title", read_only=True)
    starts_at = serializers.DateTimeField(source="event.starts_at", read_only=True)

    class Meta:
        model = Booking
        fields = ["id", "event", "event_title", "starts_at", "seats", "status", "created_at"]
        read_only_fields = fields
