# ADR-004: Send confirmation emails from a bounded queue

- Status: accepted
- Date: 2026-12-08
- Supersedes: nothing. Extends ADR-003 (the booking rule in the database).

## Context

Sending the confirmation email inside the booking request made a fast booking wait for a slow mail
server (`docs/queue-trace.md`). The room belongs to the guest as soon as the reservation commits,
so waiting for the email delays the response without changing the booking outcome. An unbounded
queue avoids waiting but lets queued jobs grow until memory runs out, taking bookings down with
the process.

## Decision

Send confirmations from a **bounded in-memory queue** drained by a background worker.

- The queue defaults to capacity `10` (`HOTEL_QUEUE_CAPACITY`) and `1` worker (`HOTEL_WORKERS`).
- When the queue is full, a confirmation is **refused and counted** (`notificationsRejected`)
  without blocking; the reservation still succeeds.
- Four counters are exposed on `GET /stats`: `notificationsAccepted`,
  `notificationsRejected`, `notificationsCompleted`, and `notificationsQueued`, following
  `accepted = completed + queued` once nothing is in flight.
- Stopping the app drains the queue (`drain=True`) before shutting down the worker.

## Alternatives considered

- **Actor**: would serialise bookings per room and move the booking rule out of the database, which
  ADR-003 already keeps in PostgreSQL.
- **Reactive pipeline**: fits multi-stage streaming with built-in backpressure, which is heavier
  than needed for one fire-and-forget stage.
- **Fork-join**: splits work and waits for completion, whereas email sending is not part of the
  booking result and nobody waits for it.
- **Structured concurrency**: keeps child tasks within a parent scope, whereas confirmation emails
  must outlive the request.
- **Software transactional memory**: composes shared in-memory state, whereas there is no shared
  state to compose here.

## Consequences

- Under a burst, some guests get a confirmed room without a queued confirmation email, which is
  explicitly counted in `notificationsRejected` rather than hidden.
- Because the queue is in memory, a killed process (`kill -9`) or crash loses queued emails with
  no record of what was lost, while polite shutdown (`Ctrl+C`) drains them.
- Booking success and confirmation delivery are decoupled, so slow or failing email delivery does
  not block or fail room reservations.

## When to revisit

- When losing queued confirmations on crash or `kill -9` is no longer acceptable (addressed via a
  transactional outbox in P17).
- When `notificationsRejected` is regularly above zero during normal traffic, indicating the queue
  bound, worker count, or sender latency needs adjustment.
- When multiple distinct background job types emerge beyond simple confirmation emails.