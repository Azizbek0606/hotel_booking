## Nima uchun koddan oldin dizayn qilish kerak

Past darajadagi dizayn qaysi klasslar mavjudligini, ularning har biri qanday ma'lumotlarni saqlashini, qaysi usullarga ega ekanligini va qaysi klass qaysi birini chaqirishini hal qiladi.

# P04 design notes
## Refactoring
Must stay the same:
- The tests from Step 2 (6 tasi ham o‘tishi kerak)
- The demo output (P03 dagi 9 qator)
- The race demo (“Double booking!”)
## What our code breaks

- BookingService asks for exactly ReservationStore (D: dependency inversion).
  In P07 we would have to edit BookingService just to use a database.

- BookingService asks for exactly EmailSender (D and O).
  Adding SMS confirmations would force us to open and change BookingService, even though the booking rules stay the same.

## Proof and write three lines: tests 6, demo same, race still double-booked.

# P06 design notes

## Modules

| Modul | Public contract (boshqalar foydalanishi mumkin) | Internal code (faqat modul, wiring va testlar) |
|---|---|---|
| **Rooms** | `Room`, room catalog promise | `InMemoryRoomCatalog` |
| **Reservations** | `BookingService`, `BookingResult`, `Reservation`, `DateRange`, `Guest`, `ReservationStatus`, store promise | `InMemoryReservationStore` |
| **Payments** | `PaymentStatus`, payment service promise | `SimulatedPaymentService` |
| **Notifications** | `Confirmation`, notification sender promise | `EmailNotificationSender`, `SmsNotificationSender` |

## Broken on purpose
## Broken on purpose
"Reservations uses only the public contracts of other modules" failed because `hotel_booking.reservations.booking` imported `hotel_booking.notifications.internal`.
## After
- Tests: 8 passed (plus 3 architecture contracts kept).
- Demo: same 9 lines printed as before.
- Race: still double-books ("Double booking!").

# P10 design notes

- Actor: would serialise bookings per room and move the booking rule out of the database, even though ADR-003 already places the booking rule in PostgreSQL.
- Reactive pipeline: builds protocol-level backpressure across many stages, whereas confirmation delivery is a single stage that does not need multi-stage stream machinery.
- Fork-join: splits work and waits for all branches to finish, whereas sending a confirmation email is not part of the booking and nobody waits for it.
- Structured concurrency: binds tasks to a parent scope so they do not outlive it, whereas confirmation emails are meant to outlive the HTTP request.
- Software transactional memory: composes shared in-memory state changes without locks, whereas there is no shared state to compose here.
- Chosen shape — bounded queue and worker: a bounded in-memory queue with a worker and counted rejections fits single-stage fire-and-forget work that must not block the request or grow without limit.
- Remaining limit: because the queue is in memory, a process crash or `kill -9` still loses queued confirmations.

# P11 design notes

# P12b design notes

- A booking now writes two databases: the reservation in the hotel database, the deposit (120 EUR a night) in the payments database.
- The app is the coordinator: PREPARE on both, the decision in the decisions table, then COMMIT PREPARED on both (docs/adr-007-two-phase-commit.md).
- The coordinator has its own small connection pools, so phase two never waits for a connection a request is holding.
- A stuck promise is finished by hand from the decisions table (docs/two-databases.md); nothing does it automatically yet.
