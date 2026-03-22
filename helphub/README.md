# HelpHub – Smart Local Service & Rental Platform

HelpHub is a full-stack web app built with Flask that connects users with local workers, transport providers, rental services, and emergency contacts.

## 1) System Architecture

### Tech Stack
- Backend: Python + Flask + Flask-SQLAlchemy
- Frontend: HTML + CSS + JavaScript + Bootstrap
- Database: SQLite (default), MySQL-ready via connection string switch
- Auth: Session-based login with role access (User, Provider, Admin)

### High-Level Components
- Web UI Layer (Jinja templates)
- Application Layer (Flask routes + business logic)
- Data Layer (SQLAlchemy models + SQLite DB)
- Static Layer (CSS, JS, uploads)

## 2) Core Modules Implemented

- Household Services
- Rural Services
- Transport Services
- Rental Services
- Emergency & Public Services
- Worker Verification + Trust Score
- Booking + Payment Flow
- Review & Rating System
- Complaints Handling
- Admin Analytics Dashboard

## 3) Roles and Capabilities

### User (Customer)
- Register/login
- Search services by module/category/location
- View provider profile
- Book workers
- Book rentals
- Access emergency contacts
- Make payments
- Submit reviews
- Raise complaints

### Worker (Service Provider)
- Register with ID proof and profile photo
- Set category and availability
- Update profile
- Accept/reject/complete bookings
- View completed jobs and earnings
- Build trust score via reviews/verification

### Admin
- Approve/reject/delete worker profiles
- Verify workers
- Manage categories
- Monitor bookings and complaints
- View analytics (users, workers, active bookings, earnings, complaints)

## 4) Database Schema

See full SQL in [schema.sql](schema.sql).

Main tables:
- users
- service_categories
- service_providers
- bookings
- rental_items
- rental_bookings
- emergency_contacts
- payments
- reviews
- complaints

## 5) Backend API Design

### Public APIs
- GET /api/providers?location=&category=
- GET /api/emergency?location=
- GET /api/rentals

### Authenticated API
- POST /api/bookings
  - Body JSON:
    {
      "provider_id": 1,
      "preferred_time": "Tomorrow 10 AM",
      "message": "Need plumbing service"
    }

## 6) Web Pages

Implemented pages:
- Home
- Login
- User Registration
- Provider Registration
- Service Categories / Search
- Worker Profile + Reviews
- Service Booking
- Payment
- User Dashboard
- Provider Dashboard
- Admin Dashboard
- Transport Services
- Rentals + Rental Booking
- Emergency Contacts
- Complaint Submission

## 7) Full Booking Workflow

1. User registers and logs in
2. Worker registers and uploads verification docs
3. Admin verifies worker
4. User searches service by module/category/location
5. User sends booking request
6. Worker accepts/rejects/completes booking
7. User pays via payment page
8. User rates and reviews worker
9. Trust score updates based on rating + jobs + verification

## 8) Trust Score Logic

Trust Score is calculated out of 100:
- 50% from average rating
- 30% from completed jobs (capped)
- 20% from verification status

## 9) Run Locally (Backend Enabled)

1. Open terminal inside this folder:
   - c:\Users\HP\Desktop\HelpHub\helphub
2. Create venv:
   - python -m venv .venv
3. Activate:
   - .venv\Scripts\Activate.ps1
4. Install dependencies:
   - pip install -r requirements.txt
5. Start backend:
   - python app.py
6. Open browser:
   - http://127.0.0.1:5000

Note: If an older database schema exists, the app auto-resets schema once and reseeds data.

## 10) Demo Accounts

- Admin: admin@helphub.local / admin123
- User: user@helphub.local / user123
- Provider: ravi@helphub.local / provider123

## 11) MySQL Option

To use MySQL, update SQLAlchemy URI in app.py:
- mysql+pymysql://username:password@localhost/helphub

Then install driver:
- pip install pymysql

## 12) Future Enhancements

- AI-based worker recommendation
- Voice search
- Real-time location tracking
- Chat between user and worker
- Fraud detection engine
- Mobile app (Flutter/React Native)
- Marketplace and delivery integration
