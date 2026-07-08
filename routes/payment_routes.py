"""
routes/payment_routes.py
Razorpay payment integration endpoints (with mock fallback for demo).

Flow:
  1. POST /api/payment/order   → create Razorpay order, return order_id
  2. Frontend opens Razorpay checkout with order_id
  3. After payment, Razorpay calls POST /api/payment/verify
  4. On success, client calls POST /api/bookings with payment_id
"""

import os
import hmac
import hashlib
import uuid
from flask import Blueprint, request, jsonify

# Try to import razorpay, but allow fallback to mock
try:
    import razorpay
    RAZORPAY_AVAILABLE = True
except ImportError:
    RAZORPAY_AVAILABLE = False

payment_bp = Blueprint("payment", __name__)

RAZORPAY_KEY_ID     = os.getenv("RAZORPAY_KEY_ID", "rzp_test_Sjdo03sJMezzaQ")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "INDc15L27MhJMkRoIF30HXsi")
MERCHANT_UPI_ID     = os.getenv("MERCHANT_UPI_ID", "anshul.meshram@ptyes")

def is_demo_mode():
    """Check if we're in demo mode - dynamically checks Razorpay config."""
    # Demo mode if package not installed OR keys not set
    return not RAZORPAY_AVAILABLE or not RAZORPAY_KEY_ID or not RAZORPAY_KEY_SECRET


def _get_client():
    if not RAZORPAY_AVAILABLE:
        raise RuntimeError(
            "razorpay package is not installed. Run: pip install razorpay"
        )
    if not RAZORPAY_KEY_ID or not RAZORPAY_KEY_SECRET:
        raise RuntimeError(
            "Razorpay keys not configured. Set RAZORPAY_KEY_ID and "
            "RAZORPAY_KEY_SECRET in your .env file."
        )
    return razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))


@payment_bp.route("/api/payment/order", methods=["POST"])
def create_order():
    """
    POST /api/payment/order
    Body: { amount: <rupees>, currency: "INR", receipt: "<booking_ref>" }
    Returns: { order_id, amount, currency, key_id }
    """
    try:
        data     = request.get_json(force=True)
        amount   = int(float(data.get("amount", 0)) * 100)   # paise
        currency = data.get("currency", "INR")
        receipt  = data.get("receipt", "order_rcpt")

        if amount <= 0:
            return jsonify({"error": "amount must be greater than 0"}), 400

# Demo mode: Return a mock order that allows testing
        if is_demo_mode():
            mock_order_id = f"demo_order_{uuid.uuid4().hex[:12]}"
            return jsonify({
                "order_id": mock_order_id,
                "amount": amount,
                "currency": currency,
                "key_id": "demo_key",
                "demo_mode": True,
                "message": "Demo mode - No Razorpay configured. Payment will be simulated."
            }), 200

        client = _get_client()
        order  = client.order.create({
            "amount":   amount,
            "currency": currency,
            "receipt":  receipt,
            "payment_capture": 1,
            "notes": {
                "merchant_upi": MERCHANT_UPI_ID,
                "platform": "Eventique"
            }
        })
        return jsonify({
            "order_id":    order["id"],
            "amount":      order["amount"],
            "currency":    order["currency"],
            "key_id":      RAZORPAY_KEY_ID,
            "merchant_upi": MERCHANT_UPI_ID,
        }), 200

    except RuntimeError as exc:
        # If Razorpay not configured, fall back to demo mode
        if "not configured" in str(exc):
            mock_order_id = f"demo_order_{uuid.uuid4().hex[:12]}"
            return jsonify({
                "order_id": mock_order_id,
                "amount": data.get("amount", 0) * 100 if data else 0,
                "currency": "INR",
                "key_id": "demo_key",
                "demo_mode": True,
                "message": "Demo mode - Payment simulated."
            }), 200
        return jsonify({"error": str(exc)}), 503
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@payment_bp.route("/api/payment/verify", methods=["POST"])
def verify_payment():
    """
    POST /api/payment/verify
    Body: { razorpay_order_id, razorpay_payment_id, razorpay_signature }
    Returns: { verified: true/false }
    """
    try:
        data        = request.get_json(force=True)
        order_id    = data.get("razorpay_order_id", "")
        payment_id  = data.get("razorpay_payment_id", "")
        signature   = data.get("razorpay_signature", "")

# Demo mode: Always verify successfully
        if is_demo_mode() or order_id.startswith("demo_order"):
            # Generate a mock payment ID
            mock_payment_id = payment_id or f"demo_pay_{uuid.uuid4().hex[:12]}"
            return jsonify({
                "verified": True, 
                "payment_id": mock_payment_id,
                "demo_mode": True
            }), 200

        # Real Razorpay verification
        if not RAZORPAY_KEY_SECRET:
            return jsonify({"verified": False, "error": "Razorpay not configured"}), 400

        generated = hmac.new(
            RAZORPAY_KEY_SECRET.encode(),
            f"{order_id}|{payment_id}".encode(),
            hashlib.sha256,
        ).hexdigest()

        if generated == signature:
            return jsonify({"verified": True, "payment_id": payment_id}), 200
        return jsonify({"verified": False, "error": "Signature mismatch"}), 400

    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@payment_bp.route("/api/payment/status", methods=["GET"])
def payment_status():
    """Check if Razorpay is configured."""
    demo = is_demo_mode()
    error_msg = None
    
    if not demo:
        # Check if keys are valid (not just present)
        if RAZORPAY_KEY_ID == "your_key_id" or RAZORPAY_KEY_SECRET == "your_key_secret":
            error_msg = "Please configure valid Razorpay keys in .env file"
            demo = True
    
    return jsonify({
        "configured": not demo,
        "demo_mode": demo,
        "message": "Razorpay is configured" if not demo else ("Demo mode - " + (error_msg or "payments simulated")),
        "has_keys": bool(RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET),
        "merchant_upi": MERCHANT_UPI_ID,
    }), 200
