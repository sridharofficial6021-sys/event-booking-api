# Design decisions (interview answers)

**What is a race condition and how did you prevent overselling?** Two requests read "1 seat left" at the same
time and both book it. `select_for_update()` inside `transaction.atomic()` locks the event row: the second
request waits until the first commits, then counts the seats again. The test shows 18 bookings for 5 seats
without the lock and exactly 5 with it.

**Why also a database constraint for one booking per user?** Python checks can race too; a partial UNIQUE
constraint (user, event where status = confirmed) is enforced by the database itself.

**select_related vs prefetch_related?** `select_related` follows a foreign key with a SQL JOIN in the same
query (event → venue). `prefetch_related` runs one extra query for a reverse or many-to-many relation and joins
in Python (event → bookings). For the seat count I used `annotate(Sum(...))` so the database does the sum.

**What does a serializer do?** Converts model instances to JSON and back, and validates input (types, ranges,
password rules) before anything touches the database.

**Where does business logic live?** In `services.py`, not in views: the same booking rules work from the API,
the admin or a script, and are easy to test.

**Django vs FastAPI?** Django gives batteries — ORM, migrations, admin, auth, permissions — ideal for a
data-heavy app with an admin team. FastAPI is lighter and faster for pure APIs with async I/O and automatic
validation from type hints. I built one project with each.

**Why PostgreSQL in CI?** SQLite cannot lock individual rows, so the race test would prove nothing there.
