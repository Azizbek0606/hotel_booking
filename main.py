"""Hotel booking entry point: HTTP API, demo, and race simulation."""

from __future__ import annotations

import os
import sys
import threading
import time
from datetime import date, datetime, timedelta, timezone
from typing import Callable

import uvicorn
from redis import Redis
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from starlette.responses import Response

from hotel_booking.api import CountingReservationStore, Stats, create_app
from hotel_booking.api_cache import AvailabilityCache, RedisKeyValueStore
from hotel_booking.api_reads import ReadAnswer, ReadFrom, ReadYourWrites
from hotel_booking.notifications.internal import (
    EmailNotificationSender,
    QueuedNotificationSender,
)
from hotel_booking.reservations import (
    BookingResult,
    BookingService,
    DateRange,
    Guest,
)
from hotel_booking.reservations.internal import (
    InMemoryReservationStore,
    PostgresIdempotencyStore,
    PostgresReservationStore,
)
from hotel_booking.rooms import Room
from hotel_booking.rooms.internal import InMemoryRoomCatalog, PostgresRoomCatalog

R7 = Room("R7", "Standard")
R8 = Room("R8", "Deluxe")

MAYA = Guest("Maya", "maya@example.com")
OMAR = Guest("Omar", "omar@example.com")
NORA = Guest("Nora", "nora@example.com")

CATALOG = InMemoryRoomCatalog([R7, R8])


def nov(check_in: int, check_out: int) -> DateRange:
    return DateRange(date(2026, 11, check_in), date(2026, 11, check_out))


def names(rooms: list[Room]) -> str:
    return ", ".join(room.number for room in rooms)


def run_demo() -> None:
    store = InMemoryReservationStore()
    email = EmailNotificationSender()
    service = BookingService(CATALOG.all(), store, email)

    print(f"Free rooms 12-14 Nov: {names(service.find_free_rooms(nov(12, 14)))}")
    print(f"Maya books R7 12-14 Nov: {service.reserve(MAYA, R7, nov(12, 14))}")
    print(f"Omar books R7 13-15 Nov: {service.reserve(OMAR, R7, nov(13, 15))}")
    print(f"Nora books R7 14-16 Nov: {service.reserve(NORA, R7, nov(14, 16))}")
    print(f"Omar books R8 15-15 Nov: {service.reserve(OMAR, R8, nov(15, 15))}")
    print(f"Free rooms 12-14 Nov: {names(service.find_free_rooms(nov(12, 14)))}")
    print(f"Maya cancels R101: {service.cancel('R101')}")
    print(f"Free rooms 12-14 Nov: {names(service.find_free_rooms(nov(12, 14)))}")
    print(f"Confirmation emails sent: {email.sent}")


def run_race() -> None:
    store = InMemoryReservationStore()
    service = BookingService(
        CATALOG.all(),
        store,
        EmailNotificationSender(),
        slow_step_seconds=0.5,
    )
    stay = nov(12, 14)
    results: dict[str, BookingResult] = {}

    print("Maya and Omar both book R7 for 12-14 Nov at the same moment...")

    maya_request = threading.Thread(target=lambda: results.update(Maya=service.reserve(MAYA, R7, stay)))
    omar_request = threading.Thread(target=lambda: results.update(Omar=service.reserve(OMAR, R7, stay)))

    maya_request.start()
    time.sleep(0.1)
    omar_request.start()

    maya_request.join()
    omar_request.join()

    print(f"Maya: {results['Maya']}")
    print(f"Omar: {results['Omar']}")

    confirmed = store.count_confirmed(R7, stay)
    print(f"Confirmed reservations for R7 on 12-14 Nov: {confirmed}")
    print(
        "Double booking! Both requests checked before either one saved."
        if confirmed > 1
        else "Only one guest has R7."
    )


def run_api() -> None:
    engine = create_engine(
        f"postgresql+psycopg://hotel:hotel@localhost:{os.getenv('HOTEL_DB_PORT', '5477')}/hotel"
    )
    replica = create_engine(
        f"postgresql+psycopg://hotel:hotel@localhost:{os.getenv('HOTEL_REPLICA_PORT', '5455')}/hotel"
    )

    rooms = PostgresRoomCatalog(engine).all()

    email = EmailNotificationSender(send_seconds=float(os.getenv("HOTEL_EMAIL_SECONDS", "0")))
    notifications = QueuedNotificationSender(
        email,
        capacity=int(os.getenv("HOTEL_QUEUE_CAPACITY", "10")),
        workers=int(os.getenv("HOTEL_WORKERS", "1")),
    )

    stats = Stats()

    redis = Redis(
        host="localhost",
        port=int(os.getenv("HOTEL_REDIS_PORT", "6379")),
        decode_responses=True,
    )
    redis.ping()
    cache = AvailabilityCache(RedisKeyValueStore(redis))

    slow_step = float(os.getenv("HOTEL_SLOW_STEP", "0"))
    own_writes = ReadYourWrites(
        lambda: datetime.now(timezone.utc),
        timedelta(seconds=int(os.getenv("HOTEL_READ_YOUR_WRITES_SECONDS", "5"))),
    )

    def unit_of_work(work):
        with Session(engine) as session:
            store = PostgresReservationStore(session, rooms)
            keys = PostgresIdempotencyStore(session)
            answer = work(
                BookingService(
                    rooms,
                    CountingReservationStore(store, stats),
                    notifications,
                    slow_step_seconds=slow_step,
                ),
                keys,
            )
            if 200 <= answer.status_code < 300:
                store.save_changes()
            else:
                session.rollback()
            return answer

    def read_on(database: Engine, work: Callable[[BookingService], Response]) -> Response:
        with Session(database) as session:
            store = PostgresReservationStore(session, rooms)
            return work(BookingService(rooms, CountingReservationStore(store, stats), notifications))

    def reads(wanted: ReadFrom, work: Callable[[BookingService], Response]) -> ReadAnswer:
        if wanted == ReadFrom.REPLICA:
            try:
                return ReadAnswer(read_on(replica, work), ReadFrom.REPLICA)
            except OperationalError as error:
                details = " ".join(str(error.orig).split())
                print(f"The replica did not answer ({details}); reading from the primary.")
        return ReadAnswer(read_on(engine, work), ReadFrom.PRIMARY)

    app = create_app(rooms, unit_of_work, reads, own_writes, stats, cache)
    port = int(os.getenv("HOTEL_PORT", "5080"))
    uvicorn.run(app, host="127.0.0.1", port=port)


if __name__ == "__main__":
    if "--race" in sys.argv:
        run_race()
    elif "--demo" in sys.argv:
        run_demo()
    else:
        run_api()