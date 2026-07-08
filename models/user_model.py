"""
models/user_model.py
Data-access layer for the 'users' collection (login / signup / roles).
"""

import os
import jwt
import bcrypt
from bson import ObjectId
from datetime import datetime, timedelta
from config.db import get_db

JWT_SECRET = os.getenv("JWT_SECRET", "change-me")
JWT_EXPIRY_HOURS = 24


def serialize_user(doc, include_hash=False):
    if doc is None:
        return None
    doc["id"] = str(doc.pop("_id"))
    if not include_hash:
        doc.pop("password_hash", None)
    return doc


# ── Auth helpers ─────────────────────────────────────────────────────────────

def _hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def _check_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def generate_token(user_id: str, role: str) -> str:
    payload = {
        "sub":  user_id,
        "role": role,
        "exp":  datetime.utcnow() + timedelta(hours=JWT_EXPIRY_HOURS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def verify_token(token: str) -> dict:
    """Decode JWT; raises jwt.ExpiredSignatureError / jwt.InvalidTokenError."""
    return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])


# ── CRUD ─────────────────────────────────────────────────────────────────────

def register_user(name: str, email: str, password: str, role: str = "user"):
    db = get_db()

    if db.users.find_one({"email": email}):
        raise ValueError("An account with this email already exists.")

    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")

    doc = {
        "name":          name,
        "email":         email.lower().strip(),
        "password_hash": _hash_password(password),
        "role":          role,          # "user" | "admin"
        "created_at":    datetime.utcnow(),
    }
    result = db.users.insert_one(doc)
    user   = db.users.find_one({"_id": result.inserted_id})
    token  = generate_token(str(user["_id"]), role)
    return serialize_user(user), token


def login_user(email: str, password: str):
    db   = get_db()
    user = db.users.find_one({"email": email.lower().strip()})

    if not user or not _check_password(password, user["password_hash"]):
        raise ValueError("Invalid email or password.")

    token = generate_token(str(user["_id"]), user["role"])
    return serialize_user(user), token


def get_user_by_id(user_id: str):
    db  = get_db()
    doc = db.users.find_one({"_id": ObjectId(user_id)})
    return serialize_user(doc)
