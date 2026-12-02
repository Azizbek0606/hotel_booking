# Capacity estimate: hotel booking app

These are estimates from assumptions. P08 measured the real search; see docs/cache-experiment.md.

## Assumptions

| Assumption | Value | Reason |
|---|---|---|
| Visitors per day | 1,440 | the booking page today: about one visitor a minute |
| Searches per visitor | 20 | guests try several dates |
| Bookings per day | 20 | 40 rooms, most stays are two nights |
| Peak factor | 10 | Friday evenings and holiday sales |
| Queries per search | 40 | FindFreeRooms asks once per room |

## Results

| Number | Calculation | Result |
|---|---|---|
| Searches, average | 28,800 ÷ 86,400 s | 0.33 per second |
| Searches, peak | 0.33 × 10 | 3.33 per second = 200 a minute (S1) |
| Database queries, peak | 3.33 × 40 rooms | 133 per second |
| Storage | 20 × 365 × 600 bytes | 4.38 MB a year |
| Bandwidth, peak | 3.33 × 2 KB and 0.17 × 2 MB | search 6.67 KB/s, photos 333 KB/s |

## Measured (P08)

- p95 of 1,000 searches for 12–14 Nov, target ≤ 1 s (S1): 2.5 ms with no cache, 1.3 ms with cache-aside. Both meet the target on this laptop, with two rooms and one user.
- Database queries (GET /stats): 2,000 for 1,000 searches with no cache (one question per room), 2 with the cache (one miss, then 999 hits).
