"""Hotel booking: a modular monolith with four bounded contexts.

P06: each context lives in its own sub-package with a public contract.
Imports from the sub-packages directly:
    from hotel_booking.rooms import Room
    from hotel_booking.reservations import BookingService
    from hotel_booking.notifications import Confirmation
    from hotel_booking.payments import PaymentStatus
"""
