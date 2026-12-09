# Two databases, one booking

## One after the other (Step 2)

Omar books R8 for the night of 24 December: booking R901 and a deposit of 120 EUR.

| Moment | Hotel database | Payments database |
|--------|----------------|-------------------|
| Both pieces of work done | R901 written, not committed | 120 taken from Omar, payment written, not committed |
| The hotel database commits | R901 committed: everybody can see it | still not committed |
| The app dies before the second COMMIT | R901 Confirmed | the transaction is rolled back: no payment, Omar still has 500.00 |

A booking with no payment. Nothing anywhere records that the two belonged together, so nothing will
ever finish the second half. The only repair is by hand - `DELETE FROM reservations WHERE id = 'R901'` -
and only if somebody notices.

## Promises first (Step 2)

The same booking, R902, with `PREPARE TRANSACTION` instead of `COMMIT`.

| Moment | Hotel database | Payments database |
|--------|----------------|-------------------|
| Both prepared | booking-R902: nobody can see it | payment-R902: Omar still shows 500.00 |
| Both psql sessions closed | still prepared | still prepared |
| Decision written | decisions: R902 commit | - |
| COMMIT PREPARED on both | R902 Confirmed | 120.00 taken, Omar has 380.00 |

The promises outlived the sessions that made them. Whoever comes back - you, or a restarted
coordinator - can finish the job, because each side is still holding its half.

## The coordinator dies between the phases (Step 5)

The app was started with `HOTEL_CRASH_BETWEEN_PHASES=1`, and Maya booked R7 for 12-14 November
(docs/requests/maya-r7.json). Phase one ran, the decision was written, and the process stopped before
either database was told.

| Moment | Hotel database | Payments database |
|--------|----------------|-------------------|
| Both promised | booking-R105 prepared | payment-R105 prepared |
| Decision written | decisions: R105 commit | - |
| The app stops (`os._exit`) | booking-R105 still prepared; R7 for 12-14 Nov locked | payment-R105 still prepared; Maya still shows 260.00 |
| Maya's curl | `Recv failure: Connection was reset` - she does not know whether she has a room | |

What was left: one promise on each database, with the same reservation number, and a decisions row
that says commit. Neither database may finish on its own: the hotel database does not know what
payments answered, and payments does not know what the hotel database answered.

### Who waited, and on what

The app was started again normally, and Omar booked R7 for 13-15 November (docs/requests/omar-r7.json).
The 13th is one of Maya's nights. The pre-check found no committed booking - Maya's was only
promised - so the app inserted, and the exclusion constraint had to wait for her promise to end.
His request hung with no error and no timeout.

```
SELECT pid, state, wait_event_type, wait_event, pg_blocking_pids(pid) AS blocked_by
FROM pg_stat_activity WHERE wait_event_type = 'Lock';
 pid | state  | wait_event_type |  wait_event   | blocked_by
-----+--------+-----------------+---------------+------------
 122 | active | Lock            | transactionid | {0}
```

`{0}` is no process at all: the lock is held by a prepared transaction.

### The locks nobody holds

`SELECT locktype, relation::regclass, mode, pid FROM pg_locks WHERE pid IS NULL` listed six on the
hotel database (reservations twice, reservations_pkey, reservations_no_overlap, reservation_ids, and
the transaction id) and four on payments (accounts, accounts_pkey, payments, and the transaction id).
Every one has an empty pid: a promise holds them, not a session.

### How it was finished

| Step | Where | What |
|------|-------|------|
| Read the decision | hotel | `SELECT reservation_id, decision FROM decisions` - R105: commit |
| Finish the booking | hotel | `COMMIT PREPARED 'booking-R105'` - Omar's INSERT wakes and answers 409 Unavailable |
| Finish the deposit | payments | `COMMIT PREPARED 'payment-R105'` - Maya's 240 is taken, she has 20.00 |
| Check | both | `SELECT count(*) FROM pg_prepared_xacts` is 0 on both |

The rule for every promise left behind: decisions says commit -> `COMMIT PREPARED` on both; no row,
or abort -> `ROLLBACK PREPARED` on both. Never the other way round: a database may already have
been told.
