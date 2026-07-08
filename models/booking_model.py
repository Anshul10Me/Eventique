"""
models/booking_model.py
Data-access layer for the 'bookings' collection.
"""

from bson import ObjectId
from datetime import datetime
from config.db import get_db
from models.event_model import increment_registered


# ── Serialise ────────────────────────────────────────────────────────────────

def serialize_booking(doc):
    if doc is None:
        return None
    doc["id"] = str(doc.pop("_id"))
    return doc


# ── CRUD ─────────────────────────────────────────────────────────────────────

def get_all_bookings(user_email=None):
    db    = get_db()
    query = {"user_email": user_email} if user_email else {}
    docs  = db.bookings.find(query).sort("booked_at", -1)
    return [serialize_booking(d) for d in docs]


def get_booking_by_id(booking_id: str):
    db  = get_db()
    doc = db.bookings.find_one({"_id": ObjectId(booking_id)})
    return serialize_booking(doc)


def create_booking(data: dict):
    """
    Create a booking and decrement event capacity.
    Raises ValueError on overbooking or missing fields.
    """
    db = get_db()

    required = ["event_id", "event_title", "user_name", "user_email", "tickets"]
    for field in required:
        if not data.get(field):
            raise ValueError(f"Field '{field}' is required.")

    tickets = int(data["tickets"])
    if tickets < 1:
        raise ValueError("You must book at least 1 ticket.")

    # Check for duplicate booking by same email
    existing = db.bookings.find_one({
        "event_id":   data["event_id"],
        "user_email": data["user_email"],
    })
    if existing:
        raise ValueError("You have already booked this event.")

    # Reserve seats (raises on overbooking)
    for _ in range(tickets):
        increment_registered(data["event_id"], delta=1)

    doc = {
        "event_id":    data["event_id"],
        "event_title": data["event_title"],
        "event_date":  data.get("event_date", ""),
        "event_image": data.get("event_image", ""),
        "user_name":   data["user_name"],
        "user_email":  data["user_email"],
        "tickets":     tickets,
        "price_paid":  float(data.get("price_paid", 0)),
        "payment_id":  data.get("payment_id", ""),   # Razorpay payment id
        "status":      "confirmed",
        "booked_at":   datetime.utcnow(),
    }

    result = db.bookings.insert_one(doc)
    return serialize_booking(db.bookings.find_one({"_id": result.inserted_id}))


def cancel_booking(booking_id: str):
    """Cancel a booking and restore the seat(s) to the event."""
    db  = get_db()
    oid = ObjectId(booking_id)

    booking = db.bookings.find_one({"_id": oid})
    if not booking:
        raise ValueError("Booking not found.")

    # Restore seats
    tickets = booking.get("tickets", 1)
    increment_registered(booking["event_id"], delta=-tickets)

    result = db.bookings.delete_one({"_id": oid})
    return result.deleted_count
