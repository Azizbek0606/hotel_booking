# Hotel Booking Application - P03

A simple hotel booking system that demonstrates fundamental software design principles including low-level design with UML diagrams, requirement documentation, and race condition handling.

## Project Structure

```
hotel-booking/
├── docs/
│   ├── requirements.md     # R1–R6 requirements with examples and proof lines
│   ├── design-notes.md     # Design decisions and rationale (P03 + P04)
│   └── diagrams.drawio     # UML diagrams (Use cases, Classes, Sequences, Activity)
├── hotel_booking/          # P04: Refactored package structure
│   ├── __init__.py        # Public API
│   ├── domain.py          # Core entities (Guest, Room, Reservation, etc.)
│   ├── stores.py          # ReservationStore Protocol + InMemoryReservationStore
│   ├── notifications.py   # NotificationSender Protocol + implementations
│   └── booking.py         # BookingService + BookingResult
├── main.py                 # Application entry point (P04)
├── test_booking_service.py # 8 comprehensive tests (P04)
├── README.md              # This file
├── P04_SUMMARY.md         # P04 refactoring details
└── IMPLEMENTATION_SUMMARY.md  # P03 implementation details
```

## Features (Updated for P04)

The application supports:

- **R1 - Search**: List free rooms for given dates
- **R2 - Book**: Reserve a room with confirmation
- **R3 - No clash**: Prevent double bookings (one room, one night, one guest)
- **R4 - Cancel**: Cancel reservations (marked as Cancelled, not deleted)
- **R5 - View**: Look up reservations by ID
- **R6 - Failed message** ✨ **NEW**: Failed notifications don't lose bookings

## Key Design Decisions

### Date Range (Half-Open Interval)
- Check-in day counts, check-out day does not
- Guest books 12-14 Nov → sleeps nights of 12th and 13th
- Next guest can check in on the 14th (no conflict)

### Overlap Detection
The overlap logic lives in `DateRange.overlaps()`:
```python
def overlaps(self, other: DateRange) -> bool:
    return self.check_in < other.check_out and other.check_in < self.check_out
```

This ensures both the website and reception desk use the same rule.

## Class Architecture

```
BookingService
├── uses → ReservationStore (checks overlaps, saves reservations)
├── uses → EmailSender (sends confirmations)
└── manages → Rooms

ReservationStore
└── keeps → Reservation[]

Reservation
├── has → Guest
├── has → Room
├── owns → DateRange
└── has → ReservationStatus (Confirmed/Cancelled)
```

## Running the Application

### Normal Demo (P04)
```bash
python3 main.py
```

Expected output:
```
Free rooms 12-14 Nov: R7, R8
Maya books R7 12-14 Nov: Accepted R101
Omar books R7 13-15 Nov: Unavailable
Nora books R7 14-16 Nov: Accepted R102
Omar books R8 15-15 Nov: InvalidDates
Free rooms 12-14 Nov: R8
Maya cancels R101: True
Free rooms 12-14 Nov: R7, R8
Confirmation emails sent: 2
```

### Race Condition Demo (P04)
```bash
python3 main.py --race
```

Expected output:
```
Maya and Omar both book R7 for 12-14 Nov at the same moment...
Maya: Accepted R101
Omar: Accepted R102
Confirmed reservations for R7 on 12-14 Nov: 2
Double booking! Both requests checked before either one saved.
```

### Run Tests (P04)
```bash
python3 -m unittest test_booking_service -v
```

Expected output:
```
Ran 8 tests in 0.000s
OK
```

## The Race Condition Problem

**What happens:**
1. Maya's request checks → store is empty → answer: false (no overlap)
2. Omar's request checks → store still empty → answer: false (no overlap)
3. Maya's request saves R101
4. Omar's request saves R102 (never rechecks)
5. Result: 2 confirmed bookings for the same room and nights ❌

**Why it happens:**
Between the check (`has_overlap()`) and the action (`save()`), another request can change the data. This is a **check-then-act race condition**.

**The gap:**
```python
if self.store.has_overlap(room, stay):  # CHECK
    return BookingResult("Unavailable")
time.sleep(0.5)  # THE GAP (simulated slow operation)
self.store.save(reservation)  # ACT
```

**Future fix:** P09 will fix this with database locks and constraints.

## Design Principles Applied

### Single Responsibility
- `DateRange`: manages date logic and overlap detection
- `Reservation`: manages reservation state and cancellation
- `ReservationStore`: manages collection of reservations
- `BookingService`: orchestrates the booking workflow

### Don't Repeat Yourself (DRY)
The overlap rule is written once in `DateRange.overlaps()`. Both website and reception call the same method. When the rule changes (e.g., add cleaning day buffer), we update one place and both clients follow the new rule.

### Low-Level Design Benefits
1. **Single source of truth**: Business rules live in one place
2. **Easy to change**: Update one method, not scattered if-statements
3. **Easy to understand**: New developers read sequence diagrams instead of reverse-engineering code
4. **Testable**: Each class can be tested independently

## Test Scenarios

### Scenario 1: Normal Booking Flow
- Maya books R7 for 12-14 Nov → ✓ Accepted R101
- Omar tries R7 for 13-15 Nov → ✗ Unavailable (13th is shared)
- Nora books R7 for 14-16 Nov → ✓ Accepted R102 (14th is free)

### Scenario 2: Invalid Dates
- Omar tries R8 for 15-15 Nov → ✗ InvalidDates (check-out must be after check-in)

### Scenario 3: Cancellation
- Maya cancels R101 → ✓ Success
- R7 becomes free for 12-14 Nov again
- Reservation R101 stays in store as Cancelled (history preserved)

### Scenario 4: Race Condition
- Maya and Omar book R7 simultaneously
- Both get Accepted (bug!)
- Store has 2 confirmed bookings for same room/dates
- Demonstrates need for database-level locking

## Requirements Traceability

| Requirement | Implementation | Test Output |
|------------|----------------|-------------|
| R1 Search | `find_free_rooms()` | `Free rooms 12-14 Nov: R7, R8` |
| R2 Book | `reserve()` | `Maya books R7 12-14 Nov: Accepted R101` |
| R3 No clash | `has_overlap()` + `is_valid()` | `Omar books R7 13-15 Nov: Unavailable` |
| R4 Cancel | `cancel()` | `Maya cancels R101: True` |
| R5 View | `find()` | Email tracking: `Confirmation emails sent: 2` |

## What's Next

- **P04**: Improve design with SOLID principles (dependency inversion for EmailSender)
- **P05-P06**: Split into modules (rooms, reservations, payments, notifications)
- **P07-P08**: Add HTTP API, PostgreSQL database, caching
- **P09**: Fix race condition with database locks and constraints
- **Later**: Retries, microservices, message queues (RabbitMQ), sagas, monitoring

## Notes

- **Version 1 limitations**: In-memory storage only (no persistence)
- **Not included**: Prices, payments, logins, housekeeping (intentionally simplified)
- **Race condition**: Unfixed in this version (demonstrates the problem)
- **Thread safety**: Not implemented (single-threaded model assumed)

## Learning Objectives

✅ Understand why design before code  
✅ Write requirements with concrete examples  
✅ Create UML diagrams (use case, class, sequence, activity)  
✅ Implement classes following the design  
✅ Recognize race conditions  
✅ Understand check-then-act anti-pattern  

---

**Course**: P03/P04 - Hotel booking app: from requirements to clean architecture  
**Language**: Python 3.10+  
**Status**: Version 2.0 (Refactored with SOLID principles, 8 tests passing)

## P04 Refactoring Highlights ✨

The application has been **completely refactored** while maintaining **100% identical behavior**:

### SOLID Principles Applied
- **S**ingle Responsibility: Each module has one job
- **O**pen/Closed: Adding SMS required no changes to BookingService
- **L**iskov Substitution: All implementations are interchangeable
- **I**nterface Segregation: Small, focused Protocols
- **D**ependency Inversion: BookingService depends on abstractions, not concretions

### Key Improvements
1. **Protocols (Interfaces)**: `ReservationStore` and `NotificationSender`
2. **Testability**: FakeNotificationSender for testing failures
3. **Extensibility**: Adding SMS was 5 lines, zero changes to core logic
4. **Module Separation**: domain, stores, notifications, booking
5. **8 Tests**: Including R6 (failed message) and SMS sender

**See P04_SUMMARY.md for complete refactoring details.**
