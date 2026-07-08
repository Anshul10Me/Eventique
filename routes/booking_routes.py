"""
routes/booking_routes.py
All /api/bookings endpoints.
"""

from flask import Blueprint, request, jsonify
from models.booking_model import (
    get_all_bookings,
    get_booking_by_id,
    create_booking,
    cancel_booking,
)
from routes.auth_middleware import require_auth

bookings_bp = Blueprint("bookings", __name__)


@bookings_bp.route("/api/bookings", methods=["GET"])
@require_auth
def list_bookings():
    """
    GET /api/bookings
    Returns bookings for the logged-in user.
    Admins get all bookings.
    """
    try:
        user = request.current_user
        email = None if user.get("role") == "admin" else user.get("email")
        # Fallback: accept ?email= param for unauthenticated / demo mode
        if not email:
            email = request.args.get("email") or None
        bookings = get_all_bookings(user_email=email)
        return jsonify(bookings), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@bookings_bp.route("/api/bookings", methods=["POST"])
def add_booking():
    """
    POST /api/bookings
    Body: { event_id, event_title, event_date, event_image,
            user_name, user_email, tickets, price_paid, payment_id }
    """
    try:
        data    = request.get_json(force=True)
        booking = create_booking(data)
        return jsonify(booking), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@bookings_bp.route("/api/bookings/<booking_id>", methods=["DELETE"])
def remove_booking(booking_id):
    """DELETE /api/bookings/:id  – cancels booking and restores seat."""
    try:
        count = cancel_booking(booking_id)
        if count == 0:
            return jsonify({"error": "Booking not found"}), 404
        return jsonify({"message": "Booking cancelled"}), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500
