from django.contrib import admin

from .models import Booking, Event, Venue


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ["name", "city"]
    search_fields = ["name", "city"]


class BookingInline(admin.TabularInline):
    model = Booking
    extra = 0
    readonly_fields = ["user", "seats", "status", "created_at"]


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ["title", "venue", "starts_at", "total_seats", "seats_left"]
    list_filter = ["venue__city"]
    search_fields = ["title"]
    inlines = [BookingInline]


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["user", "event", "seats", "status", "created_at"]
    list_filter = ["status"]
