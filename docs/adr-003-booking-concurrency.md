# ADR-003: Protect the booking rule in the database

- Status: accepted
- Date: 2026-11-09
- Supersedes: nothing. Extends ADR-001 (the modular monolith) and ADR-002 (the cache).

## Context

The booking rule is: a room never has two Confirmed reservations covering the
same night. Until now that rule lived only in `BookingService.Reserve`, which
checks for an overlap and then saves. With one request at a time it holds. With
two requests at the same moment it does not: both read "no clash", both insert,
both commit, and the room is double-booked. `tools/race-http` reproduces it
every run, and `docs/interleaving.md` has the statement-by-statement trace.

The anomaly is write skew, so Repeatable Read does not stop it, and
`SELECT ... FOR UPDATE` on the reservations themselves does not stop it either:
at check time there is no overlapping row to lock.

## Decision

Enforce the rule in PostgreSQL with an exclusion constraint:

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE reservations
    ADD CONSTRAINT reservations_no_overlap
    EXCLUDE USING gist (
        room WITH =,
        daterange(check_in, check_out, '[)') WITH &&
    ) WHERE (status = 'Confirmed');
