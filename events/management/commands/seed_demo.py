"""python manage.py seed_demo — sample venues and events (made up) plus an admin user to try the API."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from events.models import Event, Venue


class Command(BaseCommand):
    help = "Create sample venues, events and a staff user (admin / admin-pass-123)."

    def handle(self, *args, **options):
        User = get_user_model()
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@example.com", "admin-pass-123")
        hall, _ = Venue.objects.get_or_create(name="Tech Park Auditorium", city="Chennai", address="OMR")
        cafe, _ = Venue.objects.get_or_create(name="Startup Cafe", city="Chennai", address="T. Nagar")
        blr, _ = Venue.objects.get_or_create(name="Innovation Hub", city="Bengaluru", address="Koramangala")
        now = timezone.now()
        samples = [
            ("Python Meetup Chennai", hall, 7, 120, 0),
            ("Intro to FastAPI Workshop", cafe, 10, 30, 299),
            ("Data Analytics Bootcamp", hall, 14, 80, 499),
            ("Freshers Career Fair", blr, 21, 200, 0),
            ("ML Paper Reading Night", cafe, 3, 2, 0),
        ]
        for title, venue, days, seats, price in samples:
            Event.objects.get_or_create(title=title, defaults={
                "venue": venue, "starts_at": now + timedelta(days=days), "total_seats": seats, "price": price,
                "description": f"{title} at {venue.name}.",
            })
        self.stdout.write(self.style.SUCCESS("Seeded sample data. Staff login: admin / admin-pass-123"))
