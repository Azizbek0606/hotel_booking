# Quality scenarios

## Stakeholders

| Who | What they care about |
|---|---|
| Guest | Finds a free room quickly; never loses a booking |
| Receptionist | Never promises one room twice; can cancel at the desk |
| Hotel manager (domain expert) | Knows the rules; wants deposits and SMS soon |
| Development team | Can change one area without breaking the others |
| Email/SMS and payment providers | Outside systems that can be slow or down |

---

## S1 · Performance: 200 guests search free rooms

| Part | S1 |
|---|---|
| Source | 200 guests |
| Stimulus | They all search free rooms for 12–14 Nov |
| Environment | Within one minute, during normal operation |
| Artifact | Free-room search in BookingService.find_free_rooms |
| Response | Correct free rooms returned to every guest |
| Measure | p95 response ≤ 1 second |
| Checked in | P08 (cache), P23 (load test) |

---

## S2 · Data integrity: no double bookings under load

| Part | S2 |
|---|---|
| Source | 100 pairs of guests |
| Stimulus | Each pair books the same room and nights at the same moment |
| Environment | Concurrent requests, production load |
| Artifact | BookingService.reserve and InMemoryReservationStore |
| Response | Exactly one Confirmed reservation per pair |
| Measure | 0 double bookings across all 100 pairs |
| Checked in | P09 |

---

## S3 · Availability: a failed message keeps the booking

| Part | S3 |
|---|---|
| Source | The email provider |
| Stimulus | It stops answering |
| Environment | For 10 minutes, during normal bookings |
| Artifact | BookingService.reserve and the notification sender |
| Response | Every valid booking is still Accepted and saved; the failed message is reported |
| Measure | 0 lost bookings; every failed message is counted |
| Checked in | P04 (R6 test, done) and P10 |

---

## S4 · Security: guests cannot read each other's reservations

| Part | S4 |
|---|---|
| Source | A guest |
| Stimulus | Tries 100 times to read another guest's reservation |
| Environment | Normal operation, authenticated session |
| Artifact | Reservation lookup (BookingService.find) |
| Response | No reservation from another guest is returned |
| Measure | 0 reservations shown to the wrong guest across all 100 attempts |
| Checked in | P21 |

---

## S5 · Modifiability: adding SMS requires no change to BookingService

| Part | S5 |
|---|---|
| Source | The hotel manager |
| Stimulus | Requests SMS confirmations in addition to email |
| Environment | Active codebase, production in use |
| Artifact | BookingService and the notification sender interface |
| Response | SMS confirmations work; BookingService is not edited |
| Measure | At most 2 files change; BookingService is not one of them |
| Checked in | P04 (SMS sender, done) |

---

## S6 · Sustainability: 20% fewer watt-hours per 1,000 searches

| Part | S6 |
|---|---|
| Source | The operations team |
| Stimulus | Runs the same 1,000 free-room searches before and after a change |
| Environment | Production server, identical workload |
| Artifact | Free-room search path, including any cache or database layer |
| Response | The same 1,000 searches complete correctly and use less energy |
| Measure | At least 20% fewer watt-hours per 1,000 completed searches |
| Checked in | P08 (cache), P24 (energy measurement) |
