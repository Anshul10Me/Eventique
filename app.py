"""
app.py
Eventique – Flask application entry point.
"""

import os
from flask import Flask, render_template
from flask_cors import CORS
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# ── App factory ───────────────────────────────────────────────────────────────

def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key")

    # Enable CORS for all API routes (restrict origins in production)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # ── Register blueprints ──────────────────────────────────────────────────
    from routes.event_routes   import events_bp
    from routes.booking_routes import bookings_bp
    from routes.auth_routes    import auth_bp
    from routes.payment_routes import payment_bp

    app.register_blueprint(events_bp)
    app.register_blueprint(bookings_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(payment_bp)

    # ── Frontend route ─────────────────────────────────────────────────────
    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def index(path):
        return render_template("index.html")

    # ── Health check ─────────────────────────────────────────────────────────
    @app.route("/api/health")
    def health():
        return {"status": "ok", "app": "Eventique"}, 200

    # ── Seed endpoint (for demo purposes) ────────────────────────────────────────
    @app.route("/api/seed", methods=["POST"])
    def seed():
        """Call this to populate demo events (run once)."""
        seed_demo_events()
        return {"message": "Seeding completed"}, 200

    # ── Global error handlers ────────────────────────────────────────────────
    @app.errorhandler(404)
    def not_found(e):
        return {"error": "Not found"}, 404

    @app.errorhandler(500)
    def server_error(e):
        return {"error": "Internal server error"}, 500

    return app


# ── Seed helper (run once to populate demo data) ─────────────────────────────

def seed_demo_events():
    """Call this once to insert seed events into MongoDB."""
    from config.db import get_db
    from models.event_model import create_event

    db = get_db()

    SEED = [
        {"title":"Design Summit 2026","category":"Conference","date":"2026-06-14","time":"09:00","location":"Grand Hall, New York","capacity":300,"registered":187,"price":199,"image":"https://images.unsplash.com/photo-1540575467063-178a50c2df87?w=800&q=80","desc":"A two-day deep-dive into the future of product design featuring world-class speakers.","tags":["Design","UX","Product"]},
        {"title":"Jazz Under the Stars","category":"Concert","date":"2026-05-30","time":"19:30","location":"Riverside Amphitheater, Chicago","capacity":500,"registered":421,"price":75,"image":"https://images.unsplash.com/photo-1516450360452-9312f5e86fc7?w=800&q=80","desc":"An unforgettable evening of live jazz from acclaimed artists beneath an open sky.","tags":["Music","Outdoor","Jazz"]},
        {"title":"Startup Founders Retreat","category":"Workshop","date":"2026-07-05","time":"10:00","location":"Mountain Lodge, Denver","capacity":80,"registered":54,"price":450,"image":"https://images.unsplash.com/photo-1559136555-9303baea8ebd?w=800&q=80","desc":"Three intensive days for early-stage founders: mentorship, investor pitches, and peer learning.","tags":["Business","Startup","Network"]},
        {"title":"Farm-to-Table Gala","category":"Gala","date":"2026-08-22","time":"18:00","location":"The Orchard Estate, Napa","capacity":150,"registered":98,"price":320,"image":"https://images.unsplash.com/photo-1414235077428-338989a2e8c0?w=800&q=80","desc":"A curated evening celebrating local agriculture with a five-course tasting menu.","tags":["Food","Wine","Luxury"]},
        {"title":"AI & Ethics Symposium","category":"Conference","date":"2026-09-10","time":"09:00","location":"Tech Center, San Francisco","capacity":400,"registered":212,"price":0,"image":"https://images.unsplash.com/photo-1677442135703-1787eea5ce01?w=800&q=80","desc":"Bringing together researchers, policymakers, and technologists on AI ethics.","tags":["AI","Ethics","Free"]},
        {"title":"Photography Masterclass","category":"Workshop","date":"2026-06-28","time":"11:00","location":"Studio 14, Los Angeles","capacity":25,"registered":19,"price":280,"image":"https://images.unsplash.com/photo-1452587925148-ce544e77e70d?w=800&q=80","desc":"Learn advanced portrait and street photography in a small, intimate group.","tags":["Photography","Art","Studio"]},
    ]

    for ev in SEED:
        try:
            existing = list(db.events.find({"title": ev["title"]}))
            
            if len(existing) == 0:
                create_event(ev)
            elif len(existing) > 1:
                # Clean up existing duplicates by keeping only the first one
                ids_to_delete = [doc["_id"] for doc in existing[1:]]
                db.events.delete_many({"_id": {"$in": ids_to_delete}})
                print(f"[Seed] Cleaned up {len(ids_to_delete)} duplicate(s) for '{ev['title']}'")
        except Exception as e:
            print(f"[Seed] Error processing '{ev['title']}': {e}")

    print(f"[Seed] ✅  Seed check and cleanup completed.")


# ── Entry point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = create_app()

    # Automatically seed demo data. Avoid duplicate calls during Flask reload.
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true" or os.environ.get("FLASK_DEBUG", "1") != "1":
        seed_demo_events()

    debug = os.getenv("FLASK_DEBUG", "1") == "1"
    app.run(debug=debug, host="0.0.0.0", port=5000)
