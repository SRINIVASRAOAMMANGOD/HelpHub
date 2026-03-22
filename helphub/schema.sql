-- HelpHub database schema (expanded MVP)
-- Compatible with SQLite. For MySQL, replace AUTOINCREMENT/BOOLEAN syntax as needed.

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(120) NOT NULL,
    phone VARCHAR(20),
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'user',
    location VARCHAR(120),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE service_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL UNIQUE,
    module VARCHAR(40) NOT NULL DEFAULT 'household',
    description TEXT
);

CREATE TABLE service_providers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    service_category_id INTEGER NOT NULL,
    name VARCHAR(120) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    location VARCHAR(120) NOT NULL,
    availability VARCHAR(100) NOT NULL DEFAULT 'Available',
    description TEXT,
    service_charge FLOAT NOT NULL DEFAULT 500,
    rating FLOAT NOT NULL DEFAULT 0,
    total_reviews INTEGER NOT NULL DEFAULT 0,
    completed_jobs INTEGER NOT NULL DEFAULT 0,
    trust_score FLOAT NOT NULL DEFAULT 0,
    verified BOOLEAN DEFAULT 0,
    phone_verified BOOLEAN DEFAULT 0,
    id_document_path VARCHAR(255),
    police_clearance_path VARCHAR(255),
    profile_photo_path VARCHAR(255),
    earnings FLOAT NOT NULL DEFAULT 0,
    is_approved BOOLEAN DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (service_category_id) REFERENCES service_categories(id)
);

CREATE TABLE bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    provider_id INTEGER NOT NULL,
    booking_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    booking_date DATETIME,
    module_type VARCHAR(30) NOT NULL DEFAULT 'service',
    service VARCHAR(120),
    preferred_time VARCHAR(100),
    message TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'Pending',
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (provider_id) REFERENCES service_providers(id)
);

CREATE TABLE rental_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(120) NOT NULL,
    rental_type VARCHAR(80) NOT NULL,
    location VARCHAR(120) NOT NULL,
    price_per_day FLOAT NOT NULL,
    availability VARCHAR(80) NOT NULL DEFAULT 'Available',
    description TEXT,
    owner_provider_id INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_provider_id) REFERENCES service_providers(id)
);

CREATE TABLE rental_bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    rental_item_id INTEGER NOT NULL,
    pickup_location VARCHAR(120) NOT NULL,
    booking_date DATETIME NOT NULL,
    duration_days INTEGER NOT NULL DEFAULT 1,
    status VARCHAR(30) NOT NULL DEFAULT 'Pending',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (rental_item_id) REFERENCES rental_items(id)
);

CREATE TABLE emergency_contacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(120) NOT NULL,
    contact_type VARCHAR(60) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    location VARCHAR(120) NOT NULL,
    details TEXT
);

CREATE TABLE payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL,
    amount FLOAT NOT NULL,
    payment_method VARCHAR(30) NOT NULL,
    payment_status VARCHAR(30) NOT NULL DEFAULT 'Pending',
    paid_at DATETIME,
    FOREIGN KEY (booking_id) REFERENCES bookings(id)
);

CREATE TABLE reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    worker_id INTEGER NOT NULL,
    rating INTEGER NOT NULL,
    comment TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (worker_id) REFERENCES service_providers(id)
);

CREATE TABLE complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    subject VARCHAR(160) NOT NULL,
    message TEXT NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'Open',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
