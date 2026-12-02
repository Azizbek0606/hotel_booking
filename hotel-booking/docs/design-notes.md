# P03 design notes

## Why design before code

Low-level design decides which classes exist, what data each one keeps, which methods it has, and which class calls which other class. By designing first, we ensure the overlap check lives in one place (DateRange.overlaps()) so both the website and reception desk call the same method. When a rule changes, we update it once and both screens follow the new rule automatically.

## Where the methods live

**Cancel()** lives in the Reservation class because cancelling changes the reservation's own status. Only the reservation knows its current status and can change it from Confirmed to Cancelled.

**HasOverlap(room, stay)** lives in the ReservationStore class because only the store can see all the reservations. It needs to check every reservation in its list to determine if any confirmed booking shares a night with the requested stay.

## Activity traces

**Omar R7 13-15 November (while Maya has 12-14):**
- Check-out after check-in? Yes (15 > 13)
- A Confirmed booking shares a night? Yes (the 13th is shared with Maya)
- Result: Unavailable, nothing saved

**Nora R7 14-16 November (while Maya has 12-14):**
- Check-out after check-in? Yes (16 > 14)
- A Confirmed booking shares a night? No (Maya's check-out is 14, Nora's check-in is 14, no shared night)
- Result: Accepted, saved as R102

**Omar R8 15-15 November:**
- Check-out after check-in? No (15 is not greater than 15)
- Result: InvalidDates, nothing saved

## Prediction

When Nora books R7 for 14-16 November after Maya has booked 12-14 November, I expect: **Accepted R102**. This is because the check-out day (14th) does not count as a night used by Maya, so Nora can check in on the 14th without conflict.

## The race

**Prediction:** When Maya and Omar both book R7 for 12-14 November at the same moment, there will be **2** Confirmed reservations for R7.

**What happened:** Both guests received "Accepted" with different reservation IDs (R101 for Maya, R102 for Omar). The store ended up with 2 Confirmed reservations for the same room and dates, violating requirement R3.

**Where the problem appears:** The problem occurs between the `HasOverlap()` check and the `Save()` call in the Reserve method. Both requests check before either one saves, so both see an empty store and both proceed to save. This is a race condition where the result depends on timing rather than logic.

# P04 design notes

## Refactoring

Refactoring means changing how the code is organized (file structure, class names, dependencies) while keeping exactly what it does for the user. The behavior must stay identical - same inputs produce same outputs. If the demo prints different lines or a test result changes, it's not a refactoring.

**Must stay the same:**
1. All 6 tests must pass before and after every move
2. The demo output must print the exact same nine lines
3. The race demo must still show "Double booking!" (refactoring doesn't fix bugs)

## What our code breaks

- **BookingService asks for exactly ReservationStore (D: dependency inversion).** In P07 we would have to edit BookingService just to use a database, even though the booking rules stay the same.

- **BookingService asks for exactly EmailSender (D and O: dependency inversion and open/closed).** Adding SMS means editing BookingService's constructor and Reserve method. We cannot easily test what happens when email fails because tests always go through the real EmailSender.

## Proof

After completing the P04 refactoring:

**Tests:** All 8 tests pass (6 original + R6 failed confirmation + SMS sender)

**Demo:** Produces the exact same 9 lines as P03:
- Free rooms 12-14 Nov: R7, R8
- Maya books R7 12-14 Nov: Accepted R101
- Omar books R7 13-15 Nov: Unavailable
- Nora books R7 14-16 Nov: Accepted R102
- Omar books R8 15-15 Nov: InvalidDates
- Free rooms 12-14 Nov: R8
- Maya cancels R101: True
- Free rooms 12-14 Nov: R7, R8
- Confirmation emails sent: 2

**Race:** Still produces double booking as expected (refactoring doesn't fix bugs):
- Both Maya and Omar get Accepted with different IDs
- 2 confirmed reservations for the same room and dates
- "Double booking! Both requests checked before either one saved."

The behavior is identical to P03, but the structure is now much cleaner with interfaces and separated modules.

# P06 design notes

## Before

Tests: 8 passing (python -m unittest -v)
Demo: 9 lines identical to P03/P04
Race: "Double booking! Both requests checked before either one saved."

## Modules

| Module | Public contract (others may use) | Internal code (only the module, wiring and tests) |
|---|---|---|
| Rooms | Room, RoomCatalog | InMemoryRoomCatalog |
| Reservations | BookingService, BookingResult, DateRange, Guest, Reservation, ReservationStatus, ReservationStore | InMemoryReservationStore |
| Payments | PaymentStatus, PaymentService | SimulatedPaymentService |
| Notifications | Confirmation, NotificationSender | EmailNotificationSender, SmsNotificationSender |

## Architecture rules

1. **Reservations uses only the public contracts of other modules.** BookingService may use the Notifications contract (Confirmation, NotificationSender), never the internal email sender directly.
2. **Rooms does not depend on any other module.** Rooms knows nothing about reservations, money or messages; it is the base everything else builds on.
3. **Payments and Notifications do not depend on Reservations.** The arrows point one way, from Reservations outwards. No dependency circle, ever.

Checked with: `lint-imports` (import-linter, pyproject.toml)

## Broken on purpose

Added `from hotel_booking.notifications.internal import EmailNotificationSender` to `reservations/booking.py`.

Result: contract "Reservations uses only the public contracts of other modules" BROKEN.
Message named: `hotel_booking.reservations.booking -> hotel_booking.notifications.internal (l.9)`

The 8 booking tests stayed green — only the architecture check caught the bad dependency. Removed the line; all 3 contracts green again.

## After

Tests: 8 passing (python -m unittest -v)
Contracts: 3 kept, 0 broken (lint-imports)
Demo: same 9 lines as P03/P04 (python main.py)
Race: still double-books (python main.py --race) — refactoring does not fix bugs

# P07 design notes

## API decisions

- **Free rooms order**: rooms are sorted in text order of their number (R10 comes before R7, because "1" < "7"). The `after` cursor uses the same text comparison, so pagination is consistent.
- **Error shape**: every error is problem details (RFC 9457) with three keys: `title`, `status`, `detail`. Clients compare `title`; `detail` is a sentence for people and may change.
- **Room type is catalog data**: the `type` field (Standard, Deluxe) comes from the rooms table. Adding a new type needs one SQL INSERT and no API change.

## API tests

- **Search** — GET /rooms/availability?checkIn=2026-11-12&checkOut=2026-11-14 → 200 with R7 and R8
- **Book, then book again** — POST Maya for R7 12–14 Nov → 201 R101; POST Omar for R7 13–15 Nov → 409 Unavailable
- **Wrong dates** — POST with checkOut = checkIn → 400 InvalidDates as application/problem+json
- **Cancel twice** — POST Maya, DELETE /reservations/R101 → 204; DELETE again → 404 NotFound

## After

Tests: 12 passing (8 behaviour + 4 API); `python -m unittest test_booking_service test_api -v`
Contracts: 3 kept, 0 broken; `lint-imports`
Demo: same 9 lines as P03/P04/P06; `python main.py --demo`
Race: still double-books; `python main.py --race`
API: 7 requests in docs/api-check.md answer exactly as expected; booking survives restart

# P08 design notes

## Cache

- **What is cached**: only GET /rooms/availability. The value is the free room numbers for one stay, for 30 seconds. The key includes a version: `availability:v{version}:{checkIn}:{checkOut}`.
- **Source of truth**: PostgreSQL. A search reads Redis first and asks the database only on a miss (cache-aside). POST and DELETE never read the cache.
- **Stale copy**: without invalidation, a search just after a booking still lists the booked room until the TTL ends. Booking still returns 409, because it reads PostgreSQL.
- **Invalidation**: a successful booking or cancel raises `availability:version`, so every older copy becomes unreachable. The TTL still limits a missed invalidation to 30 seconds.

## After

Tests: 14 passing (8 behaviour + 6 API); `python -m unittest`
Contracts: 3 kept, 0 broken; `lint-imports`
Measurements: docs/cache-experiment.md
Policy: docs/adr-002-cache-availability.md
