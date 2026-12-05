# Hotel contexts

## Words

| Word | Meaning here | Name in our code |
|---|---|---|
| Stay | Check-in to check-out, half-open: 12–14 Nov = the nights of the 12th and 13th | DateRange |
| Reservation | Guest + room + stay + status, with an id such as R101 | Reservation |
| Confirmed | The room is promised to this guest for these nights | ReservationStatus.CONFIRMED |
| Guest | A person who books and stays in a room, such as Maya | Guest |
| Room | A bookable hotel room with a number, such as R7 | Room |
| Room type | The category of a room, such as Standard or Deluxe | Room.type |
| Nightly price | How much one night in a room costs, such as $120 per night for a Deluxe room | not in code yet |
| Out of service | A room temporarily unavailable for booking, such as R8 out of service for repairs next week | not in code yet |
| Cancelled | A reservation that was called off and no longer holds the room, such as R101 cancelled at the desk | ReservationStatus.CANCELLED |
| Book | Create a reservation for a guest, room, and stay, such as Maya booking R7 for 12–14 Nov | BookingService.reserve(guest, room, stay) |
| Cancel a reservation | Cancel an existing reservation by its id, such as cancelling R101 | BookingService.cancel(reservation_id) |
| Free rooms | Rooms that have no overlapping confirmed reservation for a stay, such as free rooms for 12–14 Nov | BookingService.find_free_rooms(stay) |
| Deposit | Part of the stay price paid upfront when booking, such as a 30% deposit when a guest books | not in code yet |
| Paid | Payment succeeded and the required amount was collected for the booking | not in code yet |
| Declined | Payment failed or was rejected by the payment provider, such as an expired card | not in code yet |
| Confirmation message | Notice sent to confirm a booking, such as a confirmation email or SMS to Maya | NotificationSender.send_confirmation(reservation) |
| Sent | The confirmation message was handed to the sender without error | not in code yet |
| Failed | Sending the confirmation message raised an error, such as the email provider being down | not in code yet |

## Rooms

Job: knows which rooms the hotel sells.

| Word | Meaning here |
|---|---|
| Room | A bookable hotel room with a number, such as R7 |
| Room type | The category of a room, such as Standard or Deluxe |
| Nightly price | How much one night in a room costs, such as $120 per night for a Deluxe room |
| Out of service | A room temporarily unavailable for booking, such as R8 out of service for repairs next week |

Rules this context owns:
- A room that is out of service is not offered to guests.
- The nightly price depends on the room type (Deluxe costs more than Standard).

Needs from other contexts: nothing.
Tells other contexts: nothing.
## Reservations

Job: decides whether a guest gets a room for some nights, and keeps every reservation.

| Word | Meaning here |
|---|---|
| Stay | Check-in to check-out, half-open: 12–14 Nov = the nights of the 12th and 13th |
| Reservation | Guest + room + stay + status, with an id such as R101 |
| Confirmed | The room is promised to this guest for these nights |
| Cancelled | A reservation that was called off and no longer holds the room, such as R101 cancelled at the desk |
| Guest | A person who books and stays in a room, such as Maya |
| Book | Create a reservation for a guest, room, and stay, such as Maya booking R7 for 12–14 Nov |
| Cancel a reservation | Cancel an existing reservation by its id, such as cancelling R101 |
| Free rooms | Rooms that have no overlapping confirmed reservation for a stay, such as free rooms for 12–14 Nov |

Rules this context owns:
- A room never has two Confirmed reservations that share a night.
- Check-out must be after check-in.
- Cancelling a reservation frees its nights for new bookings.

Needs from other contexts: the list of rooms (Rooms), and deposit payment result from P17 (Payments).
Tells other contexts: ReservationConfirmed (Notifications).

## Payments

Job: takes deposits and records whether they were paid.

| Word | Meaning here |
|---|---|
| Deposit | Part of the stay price paid upfront when booking, such as a 30% deposit when a guest books |
| Paid | Payment succeeded and the required amount was collected for the booking |
| Declined | Payment failed or was rejected by the payment provider, such as an expired card |

Rules this context owns:
- The deposit is 30% of the stay’s price.
- Only a Paid deposit can be refunded.

Needs from other contexts: nothing.
Tells other contexts: nothing.

## Notifications

Job: tells guests what happened, by email or SMS.

| Word | Meaning here |
|---|---|
| Confirmation message | Notice sent to confirm a booking, such as a confirmation email or SMS to Maya |
| Sent | The confirmation message was handed to the sender without error |
| Failed | Sending the confirmation message raised an error, such as the email provider being down |

Rules this context owns:
- A failed message is recorded as Failed and never changes the reservation.

Needs from other contexts: nothing.
Tells other contexts: nothing.

## Same word, different meaning

| Word | Rooms | Reservations | Payments | Notifications |
|---|---|---|---|---|
| Status | In service / out of service | Confirmed / Cancelled | Paid / Declined | Sent / Failed |
| Room | Full room details: number, type, nightly price, and out-of-service state | Only the room number referenced on a reservation | Not used | Plain room label inside a message, such as "Room R8" |
| Cancel | Take a room out of service so it is no longer sold | Withdraw a reservation and free up those nights | Refund a deposit that was already paid | Not used |

If Notifications could overwrite a reservation's status with Failed when a message fails to send, Maya could lose her Confirmed booking for R7 even though rule R6 says a failed confirmation must not cancel or drop the reservation.

## Rule owners

| Card | Rule | Owner | Why this owner |
|---|---|---|---|
| 1 | A room never has two Confirmed reservations that share a night. | Reservations | It keeps every reservation of the room, so it can check them all together. |
| 2 | Check-out must be after check-in. | Reservations | The stay is its word, so it validates the date range before accepting a booking. |
| 3 | Cancelling a reservation frees its nights for new bookings. | Reservations | It keeps reservation statuses, and only Confirmed reservations block a room. |
| 4 | A room that is out of service is not offered to guests. | Rooms | It keeps each room's availability state and knows which rooms are on sale. |
| 5 | The nightly price depends on the room type (Deluxe costs more than Standard). | Rooms | It keeps each room's type and nightly price. |
| 6 | The deposit is 30% of the stay’s price. | Payments | Money rules belong to Payments; it calculates the deposit after asking Rooms for the nightly price. |
| 7 | Only a Paid deposit can be refunded. | Payments | It keeps each deposit's payment status and knows whether money was collected. |
| 8 | A failed message is recorded as Failed and never changes the reservation. | Notifications | It owns message delivery and status, keeping delivery failures isolated from reservations (rule R6). |

## Between contexts

### Reservations → Notifications: ReservationConfirmed (event)

Sent when: a reservation is saved as Confirmed.

Fields:
- reservationId: R101
- guestEmail: maya@example.com
- roomNumber: R7
- checkIn: 2026-11-12
- checkOut: 2026-11-14

Reservations does not wait for an answer. A failed message never changes R101 (rule R6).

Never crosses: Reservations’ list of reservations. Notifications never reads it.

### Reservations → Rooms: which rooms exist? (question)

Sent when: Reservations searches for free rooms or checks room details before booking.

What Reservations sends: stay date range or request for all bookable rooms.

The answer and its fields: list of rooms, each with room number and room type (for example: R7 Standard, R8 Deluxe).

Never crosses: Reservations’ reservation store or guest booking rules. Rooms never reads reservations.

### Reservations → Payments: take a deposit (question, from P17)

Sent when: a booking requires taking a deposit (starting in P17).

What Reservations sends: reservation id and deposit amount (for example: reservationId R101 and 30% deposit amount).

The answer and its fields: payment outcome status (Paid or Declined), plus payment reference or reason if needed.

Never crosses: Reservations’ reservation list or room availability rules. Payments never decides whether a room is free.
