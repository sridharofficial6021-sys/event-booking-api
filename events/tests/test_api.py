from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from events.models import Booking, Event, Venue

User = get_user_model()


class BaseAPITest(APITestCase):
    def setUp(self):
        self.venue = Venue.objects.create(name="Hall", city="Chennai")
        self.event = Event.objects.create(title="Python Meetup", venue=self.venue, total_seats=5,
                                          starts_at=timezone.now() + timedelta(days=3))
        self.staff = User.objects.create_user("staff", password="Str0ng-pass-1", is_staff=True)
        self.alice = User.objects.create_user("alice", password="Str0ng-pass-1")
        self.bob = User.objects.create_user("bob", password="Str0ng-pass-1")

    def login(self, username):
        r = self.client.post("/api/auth/token/", {"username": username, "password": "Str0ng-pass-1"})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")

    def book(self, seats, event=None):
        return self.client.post("/api/bookings/", {"event": (event or self.event).id, "seats": seats})


class AuthTests(BaseAPITest):
    def test_register_and_get_token(self):
        r = self.client.post("/api/auth/register/", {"username": "new", "email": "n@example.com",
                                                     "password": "Str0ng-pass-1"})
        self.assertEqual(r.status_code, 201)
        self.assertNotIn("password", r.data)
        r = self.client.post("/api/auth/token/", {"username": "new", "password": "Str0ng-pass-1"})
        self.assertIn("access", r.data)

    def test_weak_password_rejected(self):
        r = self.client.post("/api/auth/register/", {"username": "x", "password": "password"})
        self.assertEqual(r.status_code, 400)


class EventTests(BaseAPITest):
    def test_anyone_can_list_with_seats_left(self):
        r = self.client.get("/api/events/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["results"][0]["seats_left"], 5)

    def test_only_staff_can_create(self):
        body = {"title": "New", "venue_id": self.venue.id, "total_seats": 10,
                "starts_at": (timezone.now() + timedelta(days=5)).isoformat()}
        self.assertEqual(self.client.post("/api/events/", body).status_code, 401)
        self.login("alice")
        self.assertEqual(self.client.post("/api/events/", body).status_code, 403)
        self.login("staff")
        self.assertEqual(self.client.post("/api/events/", body).status_code, 201)

    def test_filters_search_and_pagination(self):
        other = Venue.objects.create(name="Hub", city="Bengaluru")
        for i in range(12):
            Event.objects.create(title=f"Talk {i}", venue=other if i % 2 else self.venue, total_seats=10,
                                 price=i * 100, starts_at=timezone.now() + timedelta(days=i + 1))
        self.assertEqual(self.client.get("/api/events/", {"city": "bengaluru"}).data["count"], 6)
        self.assertEqual(self.client.get("/api/events/", {"max_price": 300}).data["count"], 5)
        self.assertEqual(self.client.get("/api/events/", {"search": "meetup"}).data["count"], 1)
        first_page = self.client.get("/api/events/")
        self.assertEqual((first_page.data["count"], len(first_page.data["results"])), (13, 10))

    def test_list_uses_constant_number_of_queries(self):
        for i in range(10):
            Event.objects.create(title=f"E{i}", venue=self.venue, total_seats=10,
                                 starts_at=timezone.now() + timedelta(days=1))
        with self.assertNumQueries(2):          # count + page, however many events: no N+1
            self.client.get("/api/events/")


class BookingTests(BaseAPITest):
    def test_book_and_seats_decrease(self):
        self.login("alice")
        r = self.book(2)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["status"], "confirmed")
        self.assertEqual(self.client.get(f"/api/events/{self.event.id}/").data["seats_left"], 3)

    def test_must_be_logged_in(self):
        self.assertEqual(self.book(1).status_code, 401)

    def test_cannot_oversell(self):
        self.login("alice")
        self.book(4)
        self.login("bob")
        r = self.book(2)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.data["detail"], "Only 1 seat(s) left.")
        self.assertEqual(self.book(1).status_code, 201)
        self.login("staff")
        self.assertEqual(self.book(1).data["detail"], "Sold out.")

    def test_seat_limits_and_one_booking_per_user(self):
        self.login("alice")
        self.assertEqual(self.book(5).status_code, 400)
        self.assertEqual(self.book(0).status_code, 400)
        self.book(1)
        self.assertEqual(self.book(1).status_code, 409)

    def test_past_and_missing_events(self):
        past = Event.objects.create(title="Old", venue=self.venue, total_seats=5,
                                    starts_at=timezone.now() - timedelta(hours=1))
        self.login("alice")
        self.assertEqual(self.book(1, past).status_code, 409)
        self.assertEqual(self.client.post("/api/bookings/", {"event": 9999, "seats": 1}).status_code, 404)

    def test_cancel_frees_seats_and_allows_rebooking(self):
        self.login("alice")
        booking_id = self.book(4).data["id"]
        r = self.client.post(f"/api/bookings/{booking_id}/cancel/")
        self.assertEqual(r.data["status"], "cancelled")
        self.assertEqual(self.client.get(f"/api/events/{self.event.id}/").data["seats_left"], 5)
        self.assertEqual(self.client.post(f"/api/bookings/{booking_id}/cancel/").status_code, 409)
        self.assertEqual(self.book(1).status_code, 201)

    def test_users_only_see_their_own_bookings(self):
        self.login("alice")
        booking_id = self.book(1).data["id"]
        self.login("bob")
        self.assertEqual(self.client.get("/api/bookings/").data["count"], 0)
        self.assertEqual(self.client.get(f"/api/bookings/{booking_id}/").status_code, 404)
        self.assertEqual(self.client.post(f"/api/bookings/{booking_id}/cancel/").status_code, 404)

    def test_docs_available(self):
        self.assertEqual(self.client.get("/api/schema/").status_code, 200)
        self.assertEqual(Booking.objects.count(), 0)
