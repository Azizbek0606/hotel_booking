## What stopping the app does

Stopping the app with `Ctrl+C` triggers `close(drain=True)` so the background worker finishes
accepting-and-queued confirmations before stopping. Once drained, `accepted == completed` and
`queued == 0`, so a polite shutdown owes nobody an email. Without a drain, the worker stops while
items remain queued and exits with the process.

## What this design still loses

Because the queue lives in memory while reservations are committed to PostgreSQL, a killed process
(`kill -9`, container crash, or power loss) loses queued confirmations with no counter change or log
entry; the durable fix is a transactional outbox (P17) written in the same database transaction as
the booking.