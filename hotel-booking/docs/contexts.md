# Hotel contexts

## Words

| Word | Meaning here | Name in our code |
|---|---|---|
| Stay | Check-in to check-out, half-open: 12–14 Nov = the nights of the 12th and 13th | `DateRange` |
| Reservation | Guest + room + stay + status, with an id such as R101 | `Reservation` |
| Confirmed | The room is promised to this guest for these nights | `ReservationStatus.CONFIRMED` |
| Cancelled | The promise is withdrawn; the nights are free again | `ReservationStatus.CANCELLED` |
| Guest | A person who makes or holds a booking (name, email) | `Guest` |
| Room | A bookable unit in the hotel, identified by a number and a type (e.g. R7 Standard) | `Room` |
| Room type | Category of room: Standard or Deluxe; determines nightly price | `Room.type` |
| Nightly price | The price charged per night for a room, depending on its type | not in code yet |
| Out of service | A room temporarily unavailable for booking, e.g. under repair | not in code yet |
| Book | A guest or receptionist reserves a free room for a stay | `BookingService.reserve(guest, room, stay)` |
| Cancel | Withdraw a Confirmed reservation so the nights become free again | `BookingService.cancel(reservation_id)` |
| Free rooms | Rooms that have no Confirmed reservation overlapping a requested stay | `BookingService.find_free_rooms(stay)` |
| Deposit | 30% of the stay's price, taken when the guest books | not in code yet |
| Paid | A deposit that was successfully charged | not in code yet |
| Declined | A deposit that the payment provider refused | not in code yet |
| Confirmation message | A message sent to the guest to confirm their booking, by email or SMS | `NotificationSender.send_confirmation(reservation)` |
| Sent | A confirmation message that was delivered successfully | not in code yet |
| Failed | A confirmation message that could not be delivered (e.g. email server down) | not in code yet |

---

## Rooms

Job: knows which rooms the hotel sells.

| Word | Meaning here |
|---|---|
| Room | R8: a bookable unit with a number, a type and a nightly price |
| Room type | Standard or Deluxe; decides the price per night |
| Nightly price | The amount charged per night for a room of this type |
| Out of service | A room temporarily removed from sale, e.g. R8 is closed for repairs next week |

Rules this context owns:
- A room that is out of service is not offered to guests.
- The nightly price depends on the room type (Deluxe costs more than Standard).

Needs from other contexts: nothing.
Tells other contexts: the list of rooms (Reservations asks for it).

---

## Reservations

Job: decides whether a guest gets a room for some nights, and keeps every reservation.

| Word | Meaning here |
|---|---|
| Stay | Check-in to check-out, half-open: 12–14 Nov = the nights of the 12th and 13th |
| Reservation | Guest + room number + stay + status, with an id such as R101 |
| Confirmed | The room is promised to this guest for these nights |
| Cancelled | The promise is withdrawn; the nights are free again |
| Guest | The person who holds the reservation (name, email) |
| Book | Reserve a free room for a stay; produces a Confirmed reservation |
| Cancel | Withdraw a Confirmed reservation so its nights become free again |
| Free rooms | Rooms with no Confirmed reservation overlapping the requested stay |

Rules this context owns:
- A room never has two Confirmed reservations that share a night.
- Check-out must be after check-in.
- Cancelling a reservation frees its nights for new bookings.

Needs from other contexts: the list of rooms (Rooms).
Tells other contexts: ReservationConfirmed (Notifications).

---

## Payments

Job: takes deposits and records whether they were paid.

| Word | Meaning here |
|---|---|
| Deposit | 30% of the stay's price, taken when the guest books |
| Paid | A deposit that was successfully charged to the guest |
| Declined | A deposit that the payment provider refused |

Rules this context owns:
- The deposit is 30% of the stay's price.
- Only a Paid deposit can be refunded.

Needs from other contexts: nightly price (Rooms), reservation id (Reservations).
Tells other contexts: Paid or Declined (Reservations, from P17).

---

## Notifications

Job: tells guests what happened, by email or SMS.

| Word | Meaning here |
|---|---|
| Confirmation message | A message sent to the guest after their booking is confirmed, via email or SMS |
| Sent | The message was delivered successfully |
| Failed | The message could not be delivered; recorded as Failed, never changes the reservation |

Rules this context owns:
- A failed message is recorded as Failed and never changes the reservation (R6).

Needs from other contexts: ReservationConfirmed event from Reservations (reservation id, guest email, room number, check-in, check-out).
Tells other contexts: nothing.

---

## Same word, different meaning

| Word | Rooms | Reservations | Payments | Notifications |
|---|---|---|---|---|
| Room | R8: Deluxe, nightly price, in service or out of service | Just the number R8 on a reservation | Not used | Text in the message: "Room R8" |
| Status | In service / out of service | Confirmed / Cancelled | Paid / Declined | Sent / Failed |
| Cancel | Take a room off sale (mark it out of service) | Withdraw a reservation so its nights are free again | Refund a deposit | Not used |

If Notifications could change a reservation's status to Failed, Maya's booking R101 would be overwritten and she would lose room R7 because of an email outage, breaking rule R6 which says a failed message never changes the reservation.

---

## Rule owners

| Card | Rule | Owner | Why this owner |
|---|---|---|---|
| 1 | A room never has two Confirmed reservations that share a night. | Reservations | It keeps every reservation of the room, so it can check them all together. |
| 2 | Check-out must be after check-in. | Reservations | The stay is its word, and it refuses wrong dates before anything else runs. |
| 3 | Cancelling a reservation frees its nights for new bookings. | Reservations | Only Confirmed reservations block; Cancelled ones do not. Reservations keeps both. |
| 4 | A room that is out of service is not offered to guests. | Rooms | It keeps each room's availability status and decides which rooms are on sale. |
| 5 | The nightly price depends on the room type (Deluxe costs more than Standard). | Rooms | It keeps each room's type and price; no other context needs to know the difference. |
| 6 | The deposit is 30% of the stay's price. | Payments | Money rules belong to Payments; it asks Rooms for the nightly price to calculate the amount. |
| 7 | Only a Paid deposit can be refunded. | Payments | It keeps the deposit status (Paid or Declined), so only it can check whether a refund is allowed. |
| 8 | A failed message is recorded as Failed and never changes the reservation. | Notifications | It keeps the message status (Sent or Failed), so it owns what happens when delivery fails (R6). |

---

## Between contexts

### Reservations → Rooms: which rooms exist? (question)

Sent when: Reservations needs to list free rooms or accept a booking.

What Reservations asks: "Give me all rooms."

The answer and its fields:
- number: R7, R8
- type: Standard, Deluxe

Never crosses: reservation data. Rooms never reads reservations.

---

### Reservations → Payments: take a deposit (question, from P17)

Sent when: a guest books a room and a deposit must be charged (from P17).

What Reservations sends:
- reservationId: R101
- amount: 30% of the stay's nightly price total

The answer: Paid or Declined.

Never crosses: the guest's other reservations or the booking rule. Payments only handles money.

---

### Reservations → Notifications: ReservationConfirmed (event)

Sent when: a reservation is saved as Confirmed.

Fields:
- reservationId: R101
- guestEmail: maya@example.com
- roomNumber: R7
- checkIn: 2026-11-12
- checkOut: 2026-11-14

Reservations does not wait for an answer. A failed message never changes R101 (rule R6).

Never crosses: Reservations' list of reservations. Notifications never reads it.
