"""Many people book the last seats at the same moment. Needs PostgreSQL (real row locks).

SQLite locks the whole database file instead of rows, so this test is skipped there. GitHub Actions runs it
against a PostgreSQL service on every push. Locally:  POSTGRES_DB=events python manage.py test
"""

import threading
import unittest
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import connection, connections
from django.test import TransactionTestCase
from django.utils import timezone

from events.models import Booking, Event, Venue
from events.services import BookingError, book_seats

User = get_user_model()


@unittest.skipIf(connection.vendor != "postgresql", "row locking needs PostgreSQL")
class ConcurrentBookingTest(TransactionTestCase):
    def test_twenty_people_racing_for_five_seats(self):
        venue = Venue.objects.create(name="Hall", city="Chennai")
        event = Event.objects.create(title="Popular", venue=venue, total_seats=5,
                                     starts_at=timezone.now() + timedelta(days=1))
        users = [User.objects.create_user(f"u{i}", password="x") for i in range(20)]
        start = threading.Barrier(len(users))
        results = []
        lock = threading.Lock()

        def attempt(user):
            start.wait()                      # release all 20 threads at the same instant
            try:
                book_seats(user, event.id, 1)
                outcome = "ok"
            except BookingError:
                outcome = "refused"
            finally:
                connections.close_all()      # each thread has its own DB connection
            with lock:
                results.append(outcome)

        threads = [threading.Thread(target=attempt, args=(u,)) for u in users]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(results.count("ok"), 5)
        self.assertEqual(results.count("refused"), 15)
        self.assertEqual(event.seats_left(), 0)
        self.assertEqual(Booking.objects.filter(event=event).count(), 5)
