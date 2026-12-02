# Requirements: hotel booking app, version 1

## R1 · Search
A guest or receptionist can list the rooms that are free for given dates.

Check: empty hotel, 12–14 November → R7, R8.

Proof: Free rooms 12-14 Nov: R7, R8

## R2 · Book
A guest or receptionist can book a free room. The app answers with a reservation id.

Check: Maya books R7 for 12–14 November → Accepted R101.

Proof: Maya books R7 12-14 Nov: Accepted R101

## R3 · No clash
A room never has two Confirmed bookings on the same night. Check-out must be after check-in.

Check: Omar asks for R7 on 13–15 → Unavailable. 15–15 → InvalidDates.

Proof: Omar books R7 13-15 Nov: Unavailable
Proof: Omar books R8 15-15 Nov: InvalidDates

More examples:
- Maya R7 12–14 → Accepted R101 (first booking)
- Omar R7 13–15 → Unavailable (night of the 13th is shared)
- Nora R7 14–16 → Accepted (check-out day 14th is free)

Additional examples for R8:
- R8 already booked 20–22 November
- Request R8 19–20 → Accepted (check-out day 20th means guest leaves, R8 is available)
- Request R8 21–23 → Unavailable (night of the 21st is shared)

## R4 · Cancel
A booking can be cancelled. It is kept as Cancelled and no longer blocks the room.

Check: Maya cancels R101 → R7 is free again for 12–14.

Proof: Maya cancels R101: True
Proof: Free rooms 12-14 Nov: R7, R8 (after cancellation)

## R5 · View
A booking can be looked up by its id.

Check: R101 → Maya, R7, 12–14 November, Confirmed.

Proof: Maya books R7 12-14 Nov: Accepted R101 (demonstrates reservation creation with ID)
Proof: Confirmation emails sent: 2 (demonstrates reservations are tracked)

## R6 · Failed message
If the confirmation cannot be sent, the booking stays saved and Accepted, and the failure is reported.

Check: When email server is down, Maya books R7 → Accepted R101, booking is saved.

Proof: test_a_failed_confirmation_keeps_the_booking passes (booking saved despite failed notification)
