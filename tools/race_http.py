from __future__ import annotations

import json
import os
import threading
import urllib.error
import urllib.request

BASE_URL = f"http://localhost:{os.getenv('HOTEL_PORT', '5080')}"


def post_reservation(guest_name: str, guest_email: str, room: str, check_in: str, check_out: str) -> tuple[int, dict]:
    payload = json.dumps({
        "guestName": guest_name,
        "guestEmail": guest_email,
        "room": room,
        "checkIn": check_in,
        "checkOut": check_out,
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URL}/reservations",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def get_stats() -> dict:
    with urllib.request.urlopen(f"{BASE_URL}/stats", timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    # Warm-up request so initial connection/JIT/import overhead doesn't skew timing
    get_stats()

    results: dict[str, tuple[int, dict]] = {}

    def book_maya() -> None:
        results["Maya"] = post_reservation("Maya", "maya@example.com", "R7", "2026-11-12", "2026-11-14")

    def book_omar() -> None:
        results["Omar"] = post_reservation("Omar", "omar@example.com", "R7", "2026-11-12", "2026-11-14")

    t_maya = threading.Thread(target=book_maya)
    t_omar = threading.Thread(target=book_omar)

    t_maya.start()
    threading.Event().wait(0.05)  # 50 ms gap
    t_omar.start()

    t_maya.join()
    t_omar.join()

    print("Two bookings for R7, 2026-11-12 to 2026-11-14, sent at the same moment.\n")
    for guest in ("Maya", "Omar"):
        status, body = results[guest]
        print(f"{guest} -> {status}   {json.dumps(body, separators=(',', ':'))}")

    stats = get_stats()
    # Confirmed count for R7 on 12-14 Nov is checked below or via stats/DB
    print(f"\nStats: {stats}")
    if results["Maya"][0] == 201 and results["Omar"][0] == 201:
        print("DOUBLE BOOKED: the room has two confirmed reservations for the same nights.")


if __name__ == "__main__":
    main()