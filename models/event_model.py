"""
models/event_model.py
Helper functions that act as the data-access layer for the 'events' collection.
Uses in-memory storage when MongoDB is not available.
"""

from bson import ObjectId
from datetime import datetime
from config.db import get_db

# ── In-memory fallback storage ─────────────────────────────────────────────
_in_memory_events = []


def _use_memory():
    """Check if MongoDB is available, fallback to memory if not."""
    try:
        get_db()
        return False
    except Exception:
        return True


# ── Schema defaults ──────────────────────────────────────────────────────────

def _default_event():
    return {
        "title":      "",
        "category":   "Conference",
        "date":       "",
        "time":       "",
        "location":   "",
        "capacity":   100,
        "registered": 0,
        "price":      0,
        "image":      "",
        "desc":      "",
        "tags":       [],
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }


# ── Serialise ───────────────────────────────────────────────────────────────

def serialize_event(doc):
    """Convert a MongoDB document or dict to a JSON-safe dict."""
    if doc is None:
        return None
    doc = dict(doc)  # Make a copy
    if "_id" in doc:
        doc["id"] = str(doc.pop("_id"))
    doc.pop("__v", None)
    doc.pop("created_at", None)
    doc.pop("updated_at", None)
    return doc


# ── CRUD ─────────────────────────────────────────────────────────────────────

def get_all_events(filters=None):
    """Get all events. Uses in-memory if MongoDB unavailable."""
    if _use_memory():
        # Return in-memory events
        filtered = _in_memory_events
        if filters and filters.get("category"):
            filtered = [e for e in filtered if e.get("category") == filters["category"]]
        return filtered
    
    db = get_db()
    query = filters or {}
    docs = db.events.find(query).sort("date", 1)
    return [serialize_event(d) for d in docs]


def get_event_by_id(event_id: str):
    """Get a single event by ID."""
    if _use_memory():
        for e in _in_memory_events:
            if str(e.get("id")) == event_id:
                return e
        return None
    
    db = get_db()
    doc = db.events.find_one({"_id": ObjectId(event_id)})
    return serialize_event(doc)


def create_event(data: dict):
    """Validate and insert a new event; return the created doc."""
    if _use_memory():
        # Create in-memory event
        doc = {**_default_event(), **data}
        
        # Basic validation
        required = ["title", "category", "date", "time", "location", "capacity"]
        for field in required:
            if not doc.get(field):
                raise ValueError(f"Field '{field}' is required.")
        
        # Type coercion
        doc["capacity"] = int(doc["capacity"])
        doc["registered"] = int(doc.get("registered", 0))
        doc["price"] = float(doc.get("price", 0))
        doc["tags"] = _parse_tags(doc.get("tags", []))
        
        # Generate ID
        doc["id"] = str(len(_in_memory_events) + 1)
        
        _in_memory_events.append(doc)
        return doc
    
    db = get_db()
    doc = {**_default_event(), **data}

    # Basic validation
    required = ["title", "category", "date", "time", "location", "capacity"]
    for field in required:
        if not doc.get(field):
            raise ValueError(f"Field '{field}' is required.")

    # Type coercion
    doc["capacity"] = int(doc["capacity"])
    doc["registered"] = int(doc.get("registered", 0))
    doc["price"] = float(doc.get("price", 0))
    doc["tags"] = _parse_tags(doc.get("tags", []))
    doc["created_at"] = datetime.utcnow()
    doc["updated_at"] = datetime.utcnow()

    if doc["capacity"] < 1:
        raise ValueError("Capacity must be at least 1.")

    result = db.events.insert_one(doc)
    return serialize_event(db.events.find_one({"_id": result.inserted_id}))


def update_event(event_id: str, data: dict):
    """Partial update; returns the updated doc or None if not found."""
    if _use_memory():
        for i, e in enumerate(_in_memory_events):
            if str(e.get("id")) == event_id:
                allowed = ["title","category","date","time","location",
                          "capacity","price","image","desc","tags"]
                for k in allowed:
                    if k in data:
                        _in_memory_events[i][k] = data[k]
                
                if "capacity" in data:
                    _in_memory_events[i]["capacity"] = int(data["capacity"])
                if "price" in data:
                    _in_memory_events[i]["price"] = float(data["price"])
                if "tags" in data:
                    _in_memory_events[i]["tags"] = _parse_tags(data["tags"])
                
                return _in_memory_events[i]
        return None
    
    db = get_db()
    oid = ObjectId(event_id)

    allowed = ["title","category","date","time","location",
              "capacity","price","image","desc","tags"]
    update = {k: data[k] for k in allowed if k in data}

    if "capacity" in update:
        update["capacity"] = int(update["capacity"])
    if "price" in update:
        update["price"] = float(update["price"])
    if "tags" in update:
        update["tags"] = _parse_tags(update["tags"])

    update["updated_at"] = datetime.utcnow()

    db.events.update_one({"_id": oid}, {"$set": update})
    return serialize_event(db.events.find_one({"_id": oid}))


def delete_event(event_id: str):
    """Delete event and its bookings. Returns deleted count."""
    if _use_memory():
        for i, e in enumerate(_in_memory_events):
            if str(e.get("id")) == event_id:
                _in_memory_events.pop(i)
                return 1
        return 0
    
    db = get_db()
    oid = ObjectId(event_id)
    db.bookings.delete_many({"event_id": event_id})
    result = db.events.delete_one({"_id": oid})
    return result.deleted_count


def increment_registered(event_id: str, delta: int = 1):
    """Atomically adjust registered count; raises on overbooking."""
    if _use_memory():
        for e in _in_memory_events:
            if str(e.get("id")) == event_id:
                new_count = e["registered"] + delta
                if new_count > e["capacity"]:
                    spots = e["capacity"] - e["registered"]
                    raise ValueError(f"Only {spots} spot(s) left for this event.")
                if new_count < 0:
                    new_count = 0
                e["registered"] = new_count
                return
        raise ValueError("Event not found.")
    
    db = get_db()
    oid = ObjectId(event_id)

    event = db.events.find_one({"_id": oid})
    if not event:
        raise ValueError("Event not found.")

    new_count = event["registered"] + delta
    if new_count > event["capacity"]:
        spots = event["capacity"] - event["registered"]
        raise ValueError(f"Only {spots} spot(s) left for this event.")
    if new_count < 0:
        new_count = 0

    db.events.update_one({"_id": oid}, {"$set": {"registered": new_count}})


# ── Helpers ──────────────────────────────────────────────────────────────────

def _parse_tags(tags):
    if isinstance(tags, list):
        return [t.strip() for t in tags if t.strip()]
    if isinstance(tags, str):
        return [t.strip() for t in tags.split(",") if t.strip()]
    return []


# ── Initialize with demo data ───────────────────────────────────────────────
def _init_demo_events():
    """Initialize demo events in memory storage."""
    global _in_memory_events
    if not _in_memory_events:
        _in_memory_events = [
            {
                "id": "1",
                "title": "Design Summit 2026",
                "category": "Conference",
                "date": "2026-06-14",
                "time": "09:00",
                "location": "Grand Hall, New York",
                "capacity": 300,
                "registered": 187,
                "price": 199,
                "image": "https://images.unsplash.com/photo-1540575467063-178a50c2df87?w=800&q=80",
                "desc": "A two-day deep-dive into the future of product design featuring world-class speakers.",
                "tags": ["Design", "UX", "Product"],
            },
            {
                "id": "2",
                "title": "Jazz Under the Stars",
                "category": "Concert",
                "date": "2026-05-30",
                "time": "19:30",
                "location": "Riverside Amphitheater, Chicago",
                "capacity": 500,
                "registered": 421,
                "price": 75,
                "image": "https://images.unsplash.com/photo-1516450360452-9312f5e86fc7?w=800&q=80",
                "desc": "An unforgettable evening of live jazz from acclaimed artists beneath an open sky.",
                "tags": ["Music", "Outdoor", "Jazz"],
            },
            {
                "id": "3",
                "title": "Startup Founders Retreat",
                "category": "Workshop",
                "date": "2026-07-05",
                "time": "10:00",
                "location": "Mountain Lodge, Denver",
                "capacity": 80,
                "registered": 54,
                "price": 450,
                "image": "https://images.unsplash.com/photo-1559136555-9303baea8ebd?w=800&q=80",
                "desc": "Three intensive days for early-stage founders: mentorship, investor pitches, and peer learning.",
                "tags": ["Business", "Startup", "Network"],
            },
            {
                "id": "4",
                "title": "Farm-to-Table Gala",
                "category": "Gala",
                "date": "2026-08-22",
                "time": "18:00",
                "location": "The Orchard Estate, Napa",
                "capacity": 150,
                "registered": 98,
                "price": 320,
                "image": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?w=800&q=80",
                "desc": "A curated evening celebrating local agriculture with a five-course tasting menu.",
                "tags": ["Food", "Wine", "Luxury"],
            },
            {
                "id": "5",
                "title": "AI & Ethics Symposium",
                "category": "Conference",
                "date": "2026-09-10",
                "time": "09:00",
                "location": "Tech Center, San Francisco",
                "capacity": 400,
                "registered": 212,
                "price": 0,
                "image": "https://images.unsplash.com/photo-1677442135703-1787eea5ce01?w=800&q=80",
                "desc": "Bringing together researchers, policymakers, and technologists on AI ethics.",
                "tags": ["AI", "Ethics", "Free"],
            },
            {
                "id": "6",
                "title": "Photography Masterclass",
                "category": "Workshop",
                "date": "2026-06-28",
                "time": "11:00",
                "location": "Studio 14, Los Angeles",
                "capacity": 25,
                "registered": 19,
                "price": 280,
                "image": "https://images.unsplash.com/photo-1452587925148-ce544e77e70d?w=800&q=80",
                "desc": "Learn advanced portrait and street photography in a small, intimate group.",
                "tags": ["Photography", "Art", "Studio"],
            },
        ]


# Initialize demo events on module load
_init_demo_events()
