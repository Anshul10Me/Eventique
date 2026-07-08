# Eventique 🎟️ - Comprehensive Setup Guide

Welcome to Eventique! This guide will walk you through the entire process of setting up and running the project on your local machine. Follow these steps carefully, and you'll have the app running in no time.

## 📋 Prerequisites
Before you begin, ensure you have the following installed on your system:
- **Python 3.8+**: Download and install from [python.org](https://www.python.org/downloads/). *(Make sure to check "Add Python to PATH" during installation if on Windows).*
- **Git**: (Optional, but recommended) Download from [git-scm.com](https://git-scm.com/downloads)
- A Code Editor like **Visual Studio Code (VS Code)**.

---

## Project Structure

```
eventique/
├── app.py                   ← Flask entry point + app factory
├── requirements.txt
├── .env                     ← Your secrets (never commit this!)
├── .gitignore
│
├── config/
│   ├── __init__.py
│   └── db.py                ← MongoDB Atlas connection
│
├── models/
│   ├── __init__.py
│   ├── event_model.py       ← Events CRUD + schema
│   ├── booking_model.py     ← Bookings CRUD + overbooking guard
│   └── user_model.py        ← Auth (register/login/JWT)
│
├── routes/
│   ├── __init__.py
│   ├── auth_middleware.py   ← @require_auth / @require_admin decorators
│   ├── event_routes.py      ← GET/POST/PUT/DELETE /api/events
│   ├── booking_routes.py    ← GET/POST/DELETE /api/bookings
│   ├── auth_routes.py       ← /api/auth/register, /api/auth/login, /api/auth/me
│   └── payment_routes.py    ← /api/payment/order, /api/payment/verify (Razorpay)
│
└── templates/
    └── index.html           ← Full SPA frontend (same UI, connected to APIs)
```

---

## Step-by-Step Setup

### 1. Clone / copy the project
```bash
cd your-workspace
# paste the eventique folder here
```

### 2. Create a virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure MongoDB Atlas

1. Go to [cloud.mongodb.com](https://cloud.mongodb.com) → sign in
2. Create a **free M0 cluster** (if you don't have one)
3. Click **Connect → Drivers** → copy the connection string
4. Open `.env` and paste it:
   ```
   MONGO_URI="mongodb+srv://USERNAME:PASSWORD@cluster0.xxxxx.mongodb.net/?appName=Cluster0"
   ```
5. In Atlas → **Network Access** → add `0.0.0.0/0` (allow all IPs for dev)
6. In Atlas → **Database Access** → create a user with read/write permissions

### 5. Configure Razorpay (for paid events)

1. Sign up at [razorpay.com](https://razorpay.com)
2. Go to **Settings → API Keys** → generate test keys
3. Add to `.env`:
   ```
   RAZORPAY_KEY_ID="rzp_test_XXXXXXXXXX"
   RAZORPAY_KEY_SECRET="your_secret_here"
   ```
4. In `templates/index.html`, uncomment the Razorpay script tag at the bottom

### 6. Run the server
```bash
python app.py
```
Open **http://localhost:5000** in your browser.

### 7. (Optional) Seed demo events
On the **first run only**, uncomment this line in `app.py`:
```python
# seed_demo_events()
```
Then run the server once, then comment it back out.

### 8. Create an admin account
Register normally via the UI, then in MongoDB Atlas → **Browse Collections** → `users` →
update your user's `role` field from `"user"` to `"admin"`.

---

## API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/events` | Public | List all events |
| GET | `/api/events/:id` | Public | Get single event |
| POST | `/api/events` | Admin | Create event |
| PUT | `/api/events/:id` | Admin | Update event |
| DELETE | `/api/events/:id` | Admin | Delete event + bookings |
| GET | `/api/bookings` | Auth | List bookings |
| POST | `/api/bookings` | Public | Create booking |
| DELETE | `/api/bookings/:id` | Public | Cancel booking |
| POST | `/api/auth/register` | Public | Register user |
| POST | `/api/auth/login` | Public | Login user |
| GET | `/api/auth/me` | Auth | Get current user |
| POST | `/api/payment/order` | Public | Create Razorpay order |
| POST | `/api/payment/verify` | Public | Verify payment signature |
| GET | `/api/health` | Public | Health check |
