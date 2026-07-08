"""
routes/auth_routes.py
Login / signup / profile endpoints.
"""

import os
import uuid
import random
import time
from flask import Blueprint, request, jsonify
from models.user_model import register_user, login_user, get_user_by_id
from routes.auth_middleware import require_auth

auth_bp = Blueprint("auth", __name__)

# In-memory fallback for demo mode
_demo_users = {}
_otps = {}  # Temporarily store OTPs for password resets

@auth_bp.route("/api/auth/register", methods=["POST"])
def register():
    """POST /api/auth/register  body: { name, email, password }"""
    try:
        data     = request.get_json(force=True)
        name     = (data.get("name") or "").strip()
        email    = (data.get("email") or "").strip()
        password = data.get("password", "")

        if not name or not email or not password:
            return jsonify({"error": "name, email, and password are required."}), 400

        # Fallback to demo mode if MongoDB is not configured
        if not os.getenv("MONGO_URI"):
            if email in _demo_users:
                return jsonify({"error": "Email already registered."}), 409
            user_id = uuid.uuid4().hex
            user = {"id": user_id, "name": name, "email": email, "role": "user"}
            _demo_users[email] = {"user": user, "password": password}
            return jsonify({"user": user, "token": f"demo_{user_id}_{email}"}), 201

        user, token = register_user(name, email, password)
        return jsonify({"user": user, "token": token}), 201

    except ValueError as exc:
        return jsonify({"error": str(exc)}), 409
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@auth_bp.route("/api/auth/forgot-password", methods=["POST"])
def forgot_password():
    """POST /api/auth/forgot-password  body: { email }"""
    data = request.get_json(force=True)
    email = (data.get("email") or "").strip()
    if not email:
        return jsonify({"error": "Email is required"}), 400

    # Generate a 6-digit OTP and store it with a 10-minute expiry
    otp = str(random.randint(100000, 999999))
    _otps[email] = {"otp": otp, "expires": time.time() + 600}

    # Simulate sending an email/SMS by printing to the terminal
    print("\n" + "="*50)
    print(f"🔐 PASSWORD RESET OTP FOR: {email}")
    print(f"🎫 OTP CODE: {otp}")
    print("="*50 + "\n")

    # Returning OTP in the message for demo purposes so it is visible in the UI alert.
    # In production, you would remove the OTP from this response.
    return jsonify({"message": f"OTP sent! For this demo, your OTP is: {otp}"}), 200


@auth_bp.route("/api/auth/reset-password", methods=["POST"])
def reset_password():
    """POST /api/auth/reset-password  body: { email, otp, new_password }"""
    data = request.get_json(force=True)
    email = (data.get("email") or "").strip()
    otp = (data.get("otp") or "").strip()
    new_password = data.get("new_password", "")

    if not email or not otp or not new_password:
        return jsonify({"error": "Email, OTP, and new password are required"}), 400

    record = _otps.get(email)
    if not record or record["otp"] != otp or time.time() > record["expires"]:
        return jsonify({"error": "Invalid or expired OTP"}), 400

    if not os.getenv("MONGO_URI"):
        # Demo mode fallback
        if email in _demo_users:
            _demo_users[email]["password"] = new_password
    else:
        from config.db import get_db
        from werkzeug.security import generate_password_hash
        db = get_db()
        db.users.update_one({"email": email}, {"$set": {"password": generate_password_hash(new_password)}})

    del _otps[email]  # Clear the OTP after successful use
    return jsonify({"message": "Password reset successfully. Please log in."}), 200


@auth_bp.route("/api/auth/login", methods=["POST"])
def login():
    """POST /api/auth/login  body: { email, password }"""
    try:
        data     = request.get_json(force=True)
        email    = (data.get("email") or "").strip()
        password = data.get("password", "")

        if not email or not password:
            return jsonify({"error": "email and password are required."}), 400

        # Fallback to demo mode if MongoDB is not configured
        if not os.getenv("MONGO_URI"):
            if email not in _demo_users or _demo_users[email]["password"] != password:
                return jsonify({"error": "Invalid email or password."}), 401
            user = _demo_users[email]["user"]
            return jsonify({"user": user, "token": f"demo_{user['id']}_{email}"}), 200

        user, token = login_user(email, password)
        return jsonify({"user": user, "token": token}), 200

    except ValueError as exc:
        return jsonify({"error": str(exc)}), 401
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@auth_bp.route("/api/auth/me", methods=["GET"])
@require_auth
def me():
    """GET /api/auth/me  – returns current user (requires Bearer token)."""
    if not os.getenv("MONGO_URI"):
        email = request.current_user.get("email")
        if email in _demo_users:
            return jsonify(_demo_users[email]["user"]), 200
        return jsonify({"error": "User not found"}), 404

    try:
        user = get_user_by_id(request.current_user["sub"])
        if not user:
            return jsonify({"error": "User not found"}), 404
        return jsonify(user), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500
