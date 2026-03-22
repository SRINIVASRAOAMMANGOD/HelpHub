from app import app, db
from models import Booking, RentalItem, ServiceProvider, User


def assert_ok(status_code, label):
    if status_code >= 500:
        raise AssertionError(f"{label} failed with status {status_code}")


def login(client, email, password):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def run_tests():
    with app.app_context():
        client = app.test_client()

        public_routes = [
            "/",
            "/services",
            "/transport",
            "/rentals",
            "/emergency",
            "/api/providers",
            "/api/rentals",
            "/api/emergency",
        ]
        for route in public_routes:
            response = client.get(route)
            assert_ok(response.status_code, route)

        provider = ServiceProvider.query.filter_by(is_approved=True).first()
        if not provider:
            raise AssertionError("No approved provider found for tests")

        # User flow
        response = login(client, "user@helphub.local", "user123")
        assert_ok(response.status_code, "user login")

        response = client.get("/dashboard/user")
        assert_ok(response.status_code, "user dashboard")

        response = client.post(
            f"/book/{provider.id}",
            data={"service": provider.category.name, "preferred_time": "Tomorrow", "message": "Test booking"},
            follow_redirects=True,
        )
        assert_ok(response.status_code, "book service")

        booking = Booking.query.filter_by(user_id=User.query.filter_by(email="user@helphub.local").first().id).order_by(Booking.id.desc()).first()
        response = client.get(f"/payment/{booking.id}")
        assert_ok(response.status_code, "payment page")

        response = client.post(
            f"/payment/{booking.id}",
            data={"amount": 500, "payment_method": "UPI"},
            follow_redirects=True,
        )
        assert_ok(response.status_code, "payment submit")

        # Rental flow
        rental_item = RentalItem.query.first()
        if rental_item:
            response = client.get(f"/rentals/book/{rental_item.id}")
            assert_ok(response.status_code, "rental booking page")

            response = client.post(
                f"/rentals/book/{rental_item.id}",
                data={
                    "pickup_location": "Kochi",
                    "booking_date": "2026-03-20T10:00",
                    "duration_days": 2,
                },
                follow_redirects=True,
            )
            assert_ok(response.status_code, "rental booking submit")

        # Review flow (requires completed booking)
        completed_booking = Booking.query.filter_by(
            user_id=User.query.filter_by(email="user@helphub.local").first().id,
            provider_id=provider.id,
            status="Completed",
        ).first()
        if completed_booking:
            response = client.post(
                f"/review/{provider.id}",
                data={"rating": 5, "comment": "Great work from smoke test."},
                follow_redirects=True,
            )
            assert_ok(response.status_code, "review submit")

        response = client.post(
            "/complaints/new",
            data={"subject": "Smoke Test", "message": "This is a smoke test complaint."},
            follow_redirects=True,
        )
        assert_ok(response.status_code, "create complaint")

        client.get("/logout", follow_redirects=True)

        # Provider flow
        response = login(client, "ravi@helphub.local", "provider123")
        assert_ok(response.status_code, "provider login")

        response = client.get("/dashboard/provider")
        assert_ok(response.status_code, "provider dashboard")

        provider_user = User.query.filter_by(email="ravi@helphub.local").first()
        provider_profile = provider_user.service_provider
        provider_booking = Booking.query.filter_by(provider_id=provider_profile.id).order_by(Booking.id.desc()).first()
        if provider_booking:
            response = client.post(
                f"/dashboard/provider/booking/{provider_booking.id}/status",
                data={"status": "Accepted"},
                follow_redirects=True,
            )
            assert_ok(response.status_code, "provider booking update")

        client.get("/logout", follow_redirects=True)

        # Admin flow
        response = login(client, "admin@helphub.local", "admin123")
        assert_ok(response.status_code, "admin login")

        response = client.get("/dashboard/admin")
        assert_ok(response.status_code, "admin dashboard")

        response = client.post(
            "/dashboard/admin/category",
            data={"name": "SmokeCategory", "module": "household", "description": "Test"},
            follow_redirects=True,
        )
        assert_ok(response.status_code, "admin add category")

        print("Smoke tests passed")


if __name__ == "__main__":
    run_tests()
