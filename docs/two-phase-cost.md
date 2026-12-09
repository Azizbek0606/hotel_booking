# What two-phase commit costs

Measured with the Step 4 tool (`python tools/commit_cost.py`): the same job - one row in each
database - 200 times each way, after 20 to warm up, both databases in Docker Desktop on one laptop.

| Run | One after the other (median) | Two-phase commit (median) | Two-phase adds |
|-----|------------------------------|---------------------------|----------------|
| 1   | 4.9 ms                       | 11.5 ms                   | 6.6 ms         |
| 2   | 4.7 ms                       | 11.6 ms                   | 6.9 ms         |
| 3   | 5.0 ms                       | 11.6 ms                   | 6.7 ms         |

Why about two and a half times: one after the other writes to disk twice (two commits). Two-phase
commit writes five times - two PREPAREs, the decision row, two COMMIT PREPAREDs - and each waits for
its own disk.

What the number does not show: for the whole 11.6 ms the room and the guest's money are locked, not
for a moment at the end. With the two databases in different cities, every one of those writes
would also wait for the network.
