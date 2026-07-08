"""
config/db.py
MongoDB Atlas connection – single shared MongoClient instance.
"""

import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from dotenv import load_dotenv
import certifi

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb+srv://anshul10:ansh12ul@cluster0.b2pb4ox.mongodb.net/?appName=Cluster0")
DB_NAME   = "eventique"

_client = None
_db     = None


def get_db():
    """Return the database handle, creating the connection once."""
    global _client, _db
    if _db is None:
        if not MONGO_URI:
            raise RuntimeError(
                "MONGO_URI is not set. Add it to your .env file."
            )
        # Create MongoClient with TLS options for compatibility
        _client = MongoClient(
            MONGO_URI,
            serverSelectionTimeoutMS=5000,
            tlsCAFile=certifi.where()
        )
        # Ping to verify connectivity on first call
        try:
            _client.admin.command("ping")
            print("[DB] Connected to MongoDB Atlas")
        except ConnectionFailure as exc:
            raise RuntimeError(f"[DB] ERROR - Cannot reach MongoDB: {exc}") from exc
        _db = _client[DB_NAME]
        _ensure_indexes(_db)
    return _db


def _ensure_indexes(db):
    """Create indexes that speed up common queries."""
    db.events.create_index("category")
    db.events.create_index("date")
    db.bookings.create_index("event_id")
    db.bookings.create_index("user_email")
    db.users.create_index("email", unique=True)
    print("[DB] Indexes ensured.")
