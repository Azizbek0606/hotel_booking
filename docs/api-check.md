# P07 — API Check: PostgreSQL Integration

**Project:** Hotel Booking  
**Step:** 8 — Plug PostgreSQL in and prove it  
**API:** `http://localhost:5080`

---

## 1. Preparation

Avval PostgreSQL Docker containerini qayta ishga tushiramiz.

```bash
docker compose down -v
docker compose up -d
```

PostgreSQL ishga tushganini tekshirish:

```bash
docker compose ps
```

API serverni alohida terminalda ishga tushir.

- [ ] PostgreSQL container ishga tushdi.
- [ ] API server `localhost:5080` da ishlayapti.

---

## 2. API Tests

### Test 1 — Search Available Rooms

**Request:**

```bash
curl -s -w "\n%{http_code}\n" \
"http://localhost:5080/rooms/availability?checkIn=2026-11-12&checkOut=2026-11-14"
```

**Expected Response:**

```json
{
  "checkIn": "2026-11-12",
  "checkOut": "2026-11-14",
  "rooms": [
    {"number": "R7", "type": "Standard"},
    {"number": "R8", "type": "Deluxe"}
  ],
  "next": null
}
```

**Expected HTTP Status:** `200`

- [ ] Test 1 passed.

---

### Test 2 — Maya Books Room R7

**Request:**

```bash
curl -s -w "\n%{http_code}\n" \
-X POST \
-H "Content-Type: application/json" \
--data "@docs/requests/maya-r7.json" \
http://localhost:5080/reservations
```

**Expected Response:**

```json
{
  "id": "R101",
  "status": "Confirmed",
  "notificationFailed": false
}
```

**Expected HTTP Status:** `201`

- [ ] Test 2 passed.

---

### Test 3 — Omar Tries to Book an Already Reserved Room

**Request:**

```bash
curl -s -w "\n%{http_code}\n" \
-X POST \
-H "Content-Type: application/json" \
--data "@docs/requests/omar-r7.json" \
http://localhost:5080/reservations
```

**Expected Response:**

```json
{
  "title": "Unavailable",
  "status": 409,
  "detail": "The room is booked for at least one night of this stay."
}
```

**Expected HTTP Status:** `409`

- [ ] Test 3 passed.

---

### Test 4 — Invalid Booking Dates

**Request:**

```bash
curl -s -w "\n%{http_code}\n" \
-X POST \
-H "Content-Type: application/json" \
--data "@docs/requests/omar-r8.json" \
http://localhost:5080/reservations
```

**Expected Response:**

```json
{
  "title": "InvalidDates",
  "status": 400,
  "detail": "checkOut must be after checkIn."
}
```

**Expected HTTP Status:** `400`

- [ ] Test 4 passed.

---

### Test 5 — Search Rooms Again

**Request:**

```bash
curl -s -w "\n%{http_code}\n" \
"http://localhost:5080/rooms/availability?checkIn=2026-11-12&checkOut=2026-11-14"
```

**Expected Response:**

```json
{
  "checkIn": "2026-11-12",
  "checkOut": "2026-11-14",
  "rooms": [
    {"number": "R8", "type": "Deluxe"}
  ],
  "next": null
}
```

**Expected HTTP Status:** `200`

- [ ] Test 5 passed.

---

### Test 6 — Cancel Maya's Reservation

**Request:**

```bash
curl -s -w "\n%{http_code}\n" \
-X DELETE \
http://localhost:5080/reservations/R101
```

**Expected Response:**

No response body.

**Expected HTTP Status:** `204`

- [ ] Test 6 passed.

---

### Test 7 — Cancel the Same Reservation Again

**Request:**

```bash
curl -s -w "\n%{http_code}\n" \
-X DELETE \
http://localhost:5080/reservations/R101
```

**Expected Response:**

```json
{
  "title": "NotFound",
  "status": 404,
  "detail": "There is no confirmed reservation R101."
}
```

**Expected HTTP Status:** `404`

- [ ] Test 7 passed.

---

## 3. Restart Test — Data Persistence

Endi PostgreSQL ma'lumotlarni saqlab qolayotganini tekshiramiz.

### Step 1 — Maya Books R7 Again

**Request:**

```bash
curl -s -w "\n%{http_code}\n" \
-X POST \
-H "Content-Type: application/json" \
--data "@docs/requests/maya-r7.json" \
http://localhost:5080/reservations
```

**Expected Response:**

```json
{
  "id": "R102",
  "status": "Confirmed",
  "notificationFailed": false
}
```

**Expected HTTP Status:** `201`

- [ ] Maya's new reservation created (R102).

### Step 2 — Restart the API

1. API server ishlayotgan terminalda `Ctrl + C` bos.
2. API serverni qayta ishga tushir.
3. PostgreSQL containerini o'chirma.

- [ ] API successfully restarted.

### Step 3 — Search Available Rooms Again

```bash
curl -s -w "\n%{http_code}\n" \
"http://localhost:5080/rooms/availability?checkIn=2026-11-12&checkOut=2026-11-14"
```

**Expected Response:**

```json
{
  "checkIn": "2026-11-12",
  "checkOut": "2026-11-14",
  "rooms": [
    {"number": "R8", "type": "Deluxe"}
  ],
  "next": null
}
```

**Expected HTTP Status:** `200`

- [ ] R7 is still booked after restart.
- [ ] Only R8 is available.

---

## 4. Verify PostgreSQL Data

PostgreSQL ichidagi reservations jadvalini tekshiramiz.

**Command:**

```bash
docker compose exec db psql -U hotel -d hotel -c \
"SELECT id, guest_name, room, check_in, check_out, status FROM reservations ORDER BY id;"
```

**Expected Result:**

```text
  id  | guest_name | room |  check_in  |  check_out | status
------+------------+------+------------+------------+-----------
 R101 | Maya       | R7   | 2026-11-12 | 2026-11-14 | Cancelled
 R102 | Maya       | R7   | 2026-11-12 | 2026-11-14 | Confirmed
```

- [ ] R101 exists with Cancelled status.
- [ ] R102 exists with Confirmed status.
- [ ] Data persisted in PostgreSQL.

---

## 5. Final Results

| Test | Status |
|---|---|
| Test 1 — Search rooms | [ ] |
| Test 2 — Create reservation | [ ] |
| Test 3 — Conflict handling | [ ] |
| Test 4 — Invalid dates | [ ] |
| Test 5 — Availability after booking | [ ] |
| Test 6 — Cancel reservation | [ ] |
| Test 7 — Cancel again | [ ] |
| Restart test | [ ] |
| PostgreSQL verification | [ ] |

## 6. Conclusion

**P07 Step 8 completion criteria:**

- [ ] PostgreSQL stores are connected to the API.
- [ ] All 7 API tests passed.
- [ ] Reservation survives application restart.
- [ ] PostgreSQL contains R101 and R102.
- [ ] Data persistence successfully verified.

**Result:** P07 Step 8 completed successfully.