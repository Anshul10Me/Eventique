"""
routes/event_routes.py
All /api/events endpoints.
"""

from flask import Blueprint, request, jsonify
from models.event_model import (
    get_all_events,
    get_event_by_id,
    create_event,
    update_event,
    delete_event,
)
from routes.auth_middleware import require_auth, require_admin

events_bp = Blueprint("events", __name__)


@events_bp.route("/api/events", methods=["GET"])
def list_events():
    """GET /api/events  – optional ?category=<cat> query param."""
    try:
        filters = {}
        cat = request.args.get("category")
        if cat and cat != "All":
            filters["category"] = cat

        events = get_all_events(filters)
        return jsonify(events), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@events_bp.route("/api/events/<event_id>", methods=["GET"])
def get_event(event_id):
    """GET /api/events/:id"""
    try:
        event = get_event_by_id(event_id)
        if not event:
            return jsonify({"error": "Event not found"}), 404
        return jsonify(event), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


@events_bp.route("/api/events", methods=["POST"])
@require_admin
def add_event():
    """POST /api/events  – admin only."""
    try:
        data  = request.get_json(force=True)
        event = create_event(data)
        return jsonify(event), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@events_bp.route("/api/events/<event_id>", methods=["PUT"])
@require_admin
def edit_event(event_id):
    """PUT /api/events/:id  – admin only."""
    try:
        data  = request.get_json(force=True)
        event = update_event(event_id, data)
        if not event:
            return jsonify({"error": "Event not found"}), 404
        return jsonify(event), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@events_bp.route("/api/events/<event_id>", methods=["DELETE"])
@require_admin
def remove_event(event_id):
    """DELETE /api/events/:id  – admin only."""
    try:
        count = delete_event(event_id)
        if count == 0:
            return jsonify({"error": "Event not found"}), 404
        return jsonify({"message": "Event deleted"}), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500
