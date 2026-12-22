# Event Booking API

![tests](https://github.com/sridharofficial6021-sys/event-booking-api/actions/workflows/tests.yml/badge.svg)
![django](https://img.shields.io/badge/Django-REST%20Framework-092E20) ![db](https://img.shields.io/badge/PostgreSQL-row%20locking-336791)

A **Django REST Framework** API where people browse events and book seats. The hard part — and the point of
the project — is that booking **never oversells**, even when many people book the last seats at the same
moment. Seat booking runs in a database transaction that locks the event row with `SELECT … FOR UPDATE`.

## The proof

The concurrency test releases **20 threads at the same instant**, each trying to book 1 of **5 seats**, on
PostgreSQL:

| Version | Bookings created | Result |
|---|---|---|
| With `select_for_update()` (this code) | **5** | correct: 15 people told "Sold out" |
| Same code with the lock removed | **18** | oversold by 13 seats |

```python
with transaction.atomic():
    event = Event.objects.select_for_update().get(pk=event_id)   # others wait here
    left = event.seats_left()                                      # counted after earlier bookings commit
    if seats > left:
        raise BookingError("Sold out." if not left else f"Only {left} seat(s) left.", 409)
    Booking.objects.create(user=user, event=event, seats=seats)
```

## Features

- JWT login (SimpleJWT), registration with Django's password validators
- Roles: anyone reads events; only staff create/edit events and venues; users see only their own bookings
- Booking rules: 1–4 seats, one active booking per user per event (database constraint), no booking after
  the event starts, cancellation frees seats
- Filters (`city`, `starts_after`, `starts_before`, `max_price`), search, ordering, pagination
- Event list in **2 queries** however many events (`select_related` + `annotate`), checked by a test
- Swagger docs at `/api/docs/`, Django admin with bookings shown inside each event

## Endpoints

| Method | Path | Who |
|---|---|---|
| POST | `/api/auth/register/` | anyone |
| POST | `/api/auth/token/` · `/api/auth/token/refresh/` | anyone |
| GET | `/api/events/?city=chennai&max_price=300&search=python` | anyone |
| POST/PATCH/DELETE | `/api/events/`, `/api/venues/` | staff |
| GET/POST | `/api/bookings/` | logged in (own bookings only) |
| POST | `/api/bookings/{id}/cancel/` | the booking's owner |

## Run it (Linux)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py seed_demo          # sample events + staff user admin / admin-pass-123
python manage.py runserver          # http://localhost:8000/api/docs/  and  /admin/
python manage.py test
```

With PostgreSQL (needed for the race test): `docker compose up --build`, or set `POSTGRES_DB`,
`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` and run `python manage.py test`.

Try it:

```bash
curl -X POST localhost:8000/api/auth/register/ -H 'Content-Type: application/json' \
  -d '{"username":"sridhar","password":"Str0ng-pass-1"}'
TOKEN=$(curl -s -X POST localhost:8000/api/auth/token/ -H 'Content-Type: application/json' \
  -d '{"username":"sridhar","password":"Str0ng-pass-1"}' | python3 -c "import sys,json;print(json.load(sys.stdin)['access'])")
curl "localhost:8000/api/events/?city=chennai"
curl -X POST localhost:8000/api/bookings/ -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"event":1,"seats":2}'
```

## Tests

15 tests (94% coverage on PostgreSQL): auth, permissions (401/403), filters and pagination, the 2-query
list, overselling refused with the exact seats left, seat limits, one booking per user, past events,
cancel and rebook, privacy of bookings, and the 20-thread race. GitHub Actions runs them on SQLite and on a
PostgreSQL service; the race test runs only on PostgreSQL because SQLite locks the whole file, not rows.

## Licence

MIT
