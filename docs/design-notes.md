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

# P07 design notes