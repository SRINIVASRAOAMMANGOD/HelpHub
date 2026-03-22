from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

# Shared SQLAlchemy object used by the entire application.
db = SQLAlchemy()


class User(db.Model):
    """Stores login credentials, role, and profile basics."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    location = db.Column(db.String(120), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # One provider account can own one provider profile.
    service_provider = db.relationship(
        "ServiceProvider",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    # A normal user can create many bookings.
    bookings = db.relationship("Booking", back_populates="user", cascade="all, delete-orphan")
    complaints = db.relationship("Complaint", back_populates="user", cascade="all, delete-orphan")
    reviews = db.relationship("Review", back_populates="user", cascade="all, delete-orphan")


class ServiceCategory(db.Model):
    """Stores categories such as Electrician, Plumber, Taxi, etc."""

    __tablename__ = "service_categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    module = db.Column(db.String(40), nullable=False, default="household")
    description = db.Column(db.Text, nullable=True)

    providers = db.relationship("ServiceProvider", back_populates="category")


class ServiceProvider(db.Model):
    """Stores provider profile data, verification, and trust signals."""

    __tablename__ = "service_providers"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    service_category_id = db.Column(db.Integer, db.ForeignKey("service_categories.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    location = db.Column(db.String(120), nullable=False)
    availability = db.Column(db.String(100), nullable=False, default="Available")
    description = db.Column(db.Text, nullable=True)
    service_charge = db.Column(db.Float, nullable=False, default=500.0)
    rating = db.Column(db.Float, nullable=False, default=0.0)
    total_reviews = db.Column(db.Integer, nullable=False, default=0)
    completed_jobs = db.Column(db.Integer, nullable=False, default=0)
    trust_score = db.Column(db.Float, nullable=False, default=0.0)
    verified = db.Column(db.Boolean, default=False)
    phone_verified = db.Column(db.Boolean, default=False)
    id_document_path = db.Column(db.String(255), nullable=True)
    police_clearance_path = db.Column(db.String(255), nullable=True)
    profile_photo_path = db.Column(db.String(255), nullable=True)
    earnings = db.Column(db.Float, nullable=False, default=0.0)
    is_approved = db.Column(db.Boolean, default=False)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    vehicle_type = db.Column(db.String(50), nullable=True)   # e.g. Auto, Taxi, Bike Taxi
    vehicle_number = db.Column(db.String(30), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", back_populates="service_provider")
    category = db.relationship("ServiceCategory", back_populates="providers")
    bookings = db.relationship("Booking", back_populates="provider", cascade="all, delete-orphan")
    reviews = db.relationship("Review", back_populates="provider", cascade="all, delete-orphan")
    rental_items = db.relationship("RentalItem", back_populates="owner_provider", cascade="all, delete-orphan")


class Booking(db.Model):
    """Stores booking requests between users and providers."""

    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    provider_id = db.Column(db.Integer, db.ForeignKey("service_providers.id"), nullable=False)
    booking_time = db.Column(db.DateTime, default=datetime.utcnow)
    booking_date = db.Column(db.DateTime, nullable=True)
    module_type = db.Column(db.String(30), nullable=False, default="service")
    service = db.Column(db.String(120), nullable=True)
    preferred_time = db.Column(db.String(100), nullable=True)
    message = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(30), nullable=False, default="Pending")

    user = db.relationship("User", back_populates="bookings")
    provider = db.relationship("ServiceProvider", back_populates="bookings")
    payments = db.relationship("Payment", back_populates="booking", cascade="all, delete-orphan")


class RentalItem(db.Model):
    """Stores vehicles and equipment that can be rented."""

    __tablename__ = "rental_items"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    rental_type = db.Column(db.String(80), nullable=False)
    location = db.Column(db.String(120), nullable=False)
    price_per_day = db.Column(db.Float, nullable=False)
    availability = db.Column(db.String(80), nullable=False, default="Available")
    description = db.Column(db.Text, nullable=True)
    owner_provider_id = db.Column(db.Integer, db.ForeignKey("service_providers.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    owner_provider = db.relationship("ServiceProvider", back_populates="rental_items")
    bookings = db.relationship("RentalBooking", back_populates="rental_item", cascade="all, delete-orphan")


class RentalBooking(db.Model):
    """Stores rental booking requests and duration details."""

    __tablename__ = "rental_bookings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    rental_item_id = db.Column(db.Integer, db.ForeignKey("rental_items.id"), nullable=False)
    pickup_location = db.Column(db.String(120), nullable=False)
    booking_date = db.Column(db.DateTime, nullable=False)
    duration_days = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(30), nullable=False, default="Pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    rental_item = db.relationship("RentalItem", back_populates="bookings")


class EmergencyContact(db.Model):
    """Stores public emergency and utility contacts."""

    __tablename__ = "emergency_contacts"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    contact_type = db.Column(db.String(60), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    location = db.Column(db.String(120), nullable=False)
    details = db.Column(db.Text, nullable=True)


class Payment(db.Model):
    """Stores payment details for bookings."""

    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(30), nullable=False)
    payment_status = db.Column(db.String(30), nullable=False, default="Pending")
    paid_at = db.Column(db.DateTime, nullable=True)

    booking = db.relationship("Booking", back_populates="payments")


class Review(db.Model):
    """Stores user ratings and comments for providers."""

    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    worker_id = db.Column(db.Integer, db.ForeignKey("service_providers.id"), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", back_populates="reviews")
    provider = db.relationship("ServiceProvider", back_populates="reviews")


class Complaint(db.Model):
    """Stores user complaints for admin handling."""

    __tablename__ = "complaints"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    subject = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Open")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", back_populates="complaints")
