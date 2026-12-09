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

from hotel_booking.api import CountingReservationStore, Stats, create_app, problem
from hotel_booking.api_cache import AvailabilityCache, RedisKeyValueStore
from hotel_booking.api_commit import Outcome, PostgresDecisionLog, PostgresParticipant, TwoPhaseCommit
from hotel_booking.api_reads import ReadAnswer, ReadFrom, ReadYourWrites
from hotel_booking.notifications.internal import (
    EmailNotificationSender,
    QueuedNotificationSender,
)
from hotel_booking.payments.internal import (
    STARTING_BALANCES,
    InMemoryPaymentService,
    PostgresPaymentService,
)
from hotel_booking.reservations import (
    BookingResult,
    BookingService,
    DateRange,
    Guest,
    IdempotencyStore,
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
    service = BookingService(CATALOG.all(), store, InMemoryPaymentService(STARTING_BALANCES), email)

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
        InMemoryPaymentService(STARTING_BALANCES),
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


class NoPayments:
    """For reads: a search or a booking page never takes a deposit, so this is never asked."""

    def take_deposit(self, reservation_id, guest_email, amount):
        raise RuntimeError("A read must not take a deposit.")


NO_PAYMENTS = NoPayments()


def between_phases(transaction: str) -> None:
    # Step 5: the coordinator dies after the decision is written and before anybody is told.
    # os._exit stops the process at once, the way a crash does: nothing unwinds, nothing is sent.
    if os.getenv("HOTEL_CRASH_BETWEEN_PHASES") == "1":
        print(f"HOTEL_CRASH_BETWEEN_PHASES: booking-{transaction} and payment-{transaction} are prepared "
              "and the decision is written; stopping before either database is told.", flush=True)
        os._exit(1)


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

    # P12b: the payments database, a second PostgreSQL that commits on its own. A stopped one must
    # answer at once, so a booking is refused in two seconds rather than hanging. pool_pre_ping
    # checks a pooled connection before using it, so a payments database that was stopped and started
    # again - as Step 3 does - is simply connected to afresh.
    payments_url = f"postgresql+psycopg://hotel:hotel@localhost:{os.getenv('HOTEL_PAYMENTS_PORT', '5466')}/payments"
    payments = create_engine(payments_url, pool_pre_ping=True, connect_args={"connect_timeout": 2})
    # P12b: the coordinator's own small pools, one per database. COMMIT PREPARED and the decision
    # never wait for a connection a request is holding, and nothing connects until it is needed.
    hotel_commits = create_engine(engine.url, pool_size=2, max_overflow=0, pool_pre_ping=True)
    payments_commits = create_engine(payments_url, pool_size=2, max_overflow=0, pool_pre_ping=True,
                                     connect_args={"connect_timeout": 2})
    coordinator = TwoPhaseCommit(PostgresDecisionLog(hotel_commits), between_phases)

    def unit_of_work(work: Callable[[BookingService, IdempotencyStore], Response]) -> Response:
        # One request: a fresh store over its own session, counted for GET /stats; save what changed
        # at the end. P11 makes it one transaction, shared by the reservations and the idempotency
        # keys, and commits only when the request succeeded - so a refused booking leaves no key
        # behind, and a crash midway leaves neither the key nor the booking.
        # P12b adds a second transaction, in the payments database, opened only when a deposit is
        # taken - so a cancel or a read never needs the payments database.
        # If work raises, closing the sessions rolls both transactions back.
        with Session(engine) as session, Session(payments) as payments_session:
            transaction = session.begin()
            store = PostgresReservationStore(session, rooms)
            keys = PostgresIdempotencyStore(session)
            deposits = PostgresPaymentService(payments_session)
            answer = work(BookingService(rooms, CountingReservationStore(store, stats), deposits, notifications,
                                         slow_step_seconds=slow_step), keys)
            store.save_changes()
            if not 200 <= answer.status_code < 300:
                transaction.rollback()  # and the payments transaction, if any, when its session closes
                return answer
            if deposits.taken_for is None:
                # A cancel, or a retry answered from its key: only the hotel database changed.
                transaction.commit()
                return answer
            # P12b: two databases changed. They commit together, or neither does.
            outcome = coordinator.commit(deposits.taken_for, [
                PostgresParticipant("booking", session, hotel_commits),
                PostgresParticipant("payment", payments_session, payments_commits),
            ])
            if outcome == Outcome.ABORTED:
                return problem(503, "NotBooked",
                               "The two databases could not both promise to commit, so nothing was booked.")
            return answer

    def read_on(database: Engine, work: Callable[[BookingService], Response]) -> Response:
        # Reads take no deposit, so they get a payment service that is never called.
        with Session(database) as session:
            store = PostgresReservationStore(session, rooms)
            return work(BookingService(rooms, CountingReservationStore(store, stats), NO_PAYMENTS, notifications))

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