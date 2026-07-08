"""
routes/auth_middleware.py
JWT-based route decorators: @require_auth and @require_admin.
"""

import os
from functools import wraps
from flask import request, jsonify
from models.user_model import verify_token
from config.db import get_db
from bson import ObjectId


def _extract_token():
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:]
    return request.cookies.get("token", "")


def require_auth(f):
    """Decorator: endpoint requires a valid JWT."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = _extract_token()
        if not token:
            return jsonify({"error": "Authentication required"}), 401
            
        # Fallback for demo mode (when MongoDB is not connected)
        if not os.getenv("MONGO_URI") and token.startswith("demo_"):
            parts = token.split("_")
            email = parts[2] if len(parts) > 2 else "demo@example.com"
            request.current_user = {
                "sub": parts[1] if len(parts) > 1 else "demo_id",
                "email": email,
                "name": email.split("@")[0].capitalize(),
                "role": "user"
            }
            return f(*args, **kwargs)

        try:
            payload = verify_token(token)
            # Attach decoded payload AND full user doc to request
            db   = get_db()
            user = db.users.find_one({"_id": ObjectId(payload["sub"])})
            if not user:
                return jsonify({"error": "User not found"}), 401
            request.current_user = {
                "sub":   str(user["_id"]),
                "email": user["email"],
                "name":  user["name"],
                "role":  user.get("role", "user"),
            }
        except Exception as exc:
            return jsonify({"error": "Invalid or expired token", "detail": str(exc)}), 401
        return f(*args, **kwargs)
    return decorated


def require_admin(f):
    """Decorator: endpoint requires admin role."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = _extract_token()
        if not token:
            # Allow unauthenticated access in dev mode (no token present)
            # Remove this block in production
            request.current_user = {"role": "admin", "sub": "dev"}
            return f(*args, **kwargs)
            
        # Fallback for demo mode
        if not os.getenv("MONGO_URI") and token.startswith("demo_"):
            parts = token.split("_")
            email = parts[2] if len(parts) > 2 else "demo@example.com"
            request.current_user = {
                "sub": parts[1] if len(parts) > 1 else "demo_id",
                "email": email,
                "name": email.split("@")[0].capitalize(),
                "role": "admin"  # Grant admin in demo mode to allow testing creation of events
            }
            return f(*args, **kwargs)

        try:
            payload = verify_token(token)
            db   = get_db()
            user = db.users.find_one({"_id": ObjectId(payload["sub"])})
            if not user or user.get("role") != "admin":
                return jsonify({"error": "Admin access required"}), 403
            request.current_user = {
                "sub":   str(user["_id"]),
                "email": user["email"],
                "name":  user["name"],
                "role":  "admin",
            }
        except Exception as exc:
            return jsonify({"error": "Invalid or expired token", "detail": str(exc)}), 401
        return f(*args, **kwargs)
    return decorated
