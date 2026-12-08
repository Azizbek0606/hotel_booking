# How far behind the replica runs

Measured on my laptop, PostgreSQL 18 in Docker, one replica on the same machine.

| Moment | replay_lag | bytes_behind |
| --- | --- | --- |
| Nothing happening | (empty) | 0 |
| Straight after inserting 200 000 rows | 3.95 ms (old) | 32 118 912 |
| One second later | 63.236 ms | 0 |

Three bursts took 73.632 ms, 0.383 ms and 73.175 ms until the replica had the last row.

Straight after the burst, replay_lag still showed the last quiet measurement:
it is the lag of the last change the replica confirmed, not of the change it
is still applying. bytes_behind is the honest number at that moment.

So a read sent to the replica within about 100 ms of a large write can miss
it, and a read within a millisecond or two of a single booking can too.

I would trust bytes_behind straight after a large write, because replay_lag
still shows the last confirmed change's age and can look quiet while the
replica is actually far behind.


## Step 5: What happens when the replica stops

### Experiment 1: Stop the replica with asynchronous replication

The replica was stopped using:

```bash
docker compose stop replica
```

The GET request for reservation `R101` returned:

```text
HTTP/1.1 500 Internal Server Error
```

The expected result was `200 OK` with `Hotel-Read-From: primary`, but the fallback to the primary was not confirmed.

The booking request for Nora (`nora-r7.json`) succeeded:

```text
201 Created
```

This shows that the booking write could still complete while the replica was stopped.

The replica was then restarted:

```bash
docker compose start replica
```

### Experiment 2: Stop the replica with synchronous replication

Synchronous replication was enabled on the primary:

```sql
ALTER SYSTEM SET synchronous_standby_names = '*';
ALTER SYSTEM SET synchronous_commit = 'remote_apply';
SELECT pg_reload_conf();
```

The replication status confirmed synchronous mode:

```text
state     | sync_state
----------+-----------
streaming | sync
```

Nora's second booking request (`nora-r8.json`) returned:

```text
201 Created
```

However, the immediate GET request for `R104` returned:

```text
HTTP/1.1 404 NotFound
Hotel-Read-From: replica
```

The response came from the replica, but the requested reservation was not found.

Next, the replica was stopped:

```bash
docker compose stop replica
```

Ali's booking request (`ali-r7.json`) was sent with a 10-second timeout. The request timed out:

```text
curl: (28) Operation timed out
HTTP code: 000
```

While the request was waiting, PostgreSQL showed:

```text
wait_event | state  | query
-----------+--------+--------
SyncRep    | active | COMMIT
```

Ali's booking was not yet visible:

```sql
SELECT count(*)
FROM reservations
WHERE guest_name = 'Ali';
```

Result:

```text
count
-----
0
```

After restarting the replica:

```bash
docker compose start replica
```

Ali's booking became visible:

```text
count
-----
1
```

This confirms that the primary had completed the booking locally but was waiting for the replica to apply the change before confirming the transaction.

### Restore asynchronous replication

Finally, synchronous replication settings were reset:

```sql
ALTER SYSTEM RESET synchronous_standby_names;
ALTER SYSTEM RESET synchronous_commit;
SELECT pg_reload_conf();
```

The final replication status was:

```text
sync_state
----------
async
```

### Conclusion

- In Experiment 1, Nora's booking succeeded while the replica was stopped, but the expected primary-read fallback was not confirmed because the GET request returned HTTP 500.
- In Experiment 2, synchronous replication caused the booking transaction to wait for the replica. Ali's request timed out, but his booking became visible after the replica restarted.
- The final configuration was restored to asynchronous replication (`sync_state = async`).

**Important observation:** A client timeout does not necessarily mean that a booking was not saved. The server may still complete the transaction after the client has stopped waiting.