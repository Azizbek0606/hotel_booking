# Quality scenarios

## Stakeholders

| Who | What they care about |
|---|---|
| Guest | Finds a free room quickly; never loses a booking |
| Receptionist | Never promises one room twice; can cancel at the desk |
| Hotel manager (domain expert) | Knows the rules; wants deposits and SMS soon |
| Development team | Can change one area without breaking the others |
| Email/SMS and payment providers | Outside systems that can be slow or down |

## S3 · Availability: a failed message keeps the booking

| Part | S3 |
|---|---|
| Source | The email provider |
| Stimulus | It stops answering |
| Environment | For 10 minutes, during normal bookings |
| Artifact | BookingService.Reserve and the notification sender |
| Response | Every valid booking is still Accepted and saved; the failed message is reported |
| Measure | 0 lost bookings; every failed message is counted |
| Checked in | P04 (R6 test, done) and P10 |

## S1 · Performance: fast free-room search under load

| Part | S1 |
|---|---|
| Source | 200 guests |
| Stimulus | They search free rooms for 12–14 Nov |
| Environment | Within one minute |
| Artifact | Free-room search in BookingService |
| Response | Correct free rooms are returned |
| Measure | p95 response ≤ 1 second |
| Checked in | P08 (cache) and P23 (load test) |

## S2 · Data integrity: no double bookings

| Part | S2 |
|---|---|
| Source | 100 pairs of guests |
| Stimulus | They book the same room and nights at the same moment |
| Environment | During normal operation |
| Artifact | BookingService.Reserve and the reservation store |
| Response | Only one guest gets the room; the other is rejected |
| Measure | Exactly 1 Confirmed reservation per pair; 0 double bookings |
| Checked in | P09 |

## S4 · Security: guests cannot read others' bookings

| Part | S4 |
|---|---|
| Source | A guest |
| Stimulus | Tries 100 times to read another guest’s reservation |
| Environment | During normal operation |
| Artifact | Reservation lookup in BookingService |
| Response | Unauthorized access is blocked |
| Measure | 0 reservations shown to the wrong guest |
| Checked in | P21 |

## S5 · Modifiability: adding SMS confirmations

| Part | S5 |
|---|---|
| Source | The hotel manager |
| Stimulus | Requests adding SMS confirmations alongside email |
| Environment | At design/development time |
| Artifact | Notification sender component |
| Response | SMS is supported without changing core booking logic |
| Measure | BookingService is not edited; at most 2 files change |
| Checked in | P04 (SMS sender, done) |

## S6 · Sustainability: lower energy per search

| Part | S6 |
|---|---|
| Source | Development team / system workload |
| Stimulus | Runs the same 1,000 searches before and after a change |
| Environment | Under standard test load |
| Artifact | Free-room search and caching layer |
| Response | Fewer server resources and energy are consumed for the same useful work |
| Measure | At least 20% fewer watt-hours per 1,000 completed searches |
| Checked in | P08 and P24 |