from datetime import date, time, timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy.dialects import mysql

from app.models import AuthRateLimit, User
from app.security import check_login_rate_limit, hash_password, rate_limit_keys, record_login_failure, utcnow

ORIGIN = "http://127.0.0.1:5173"
PASSWORD = "correct-horse-battery-7"


def get_csrf(client):
    response = client.get("/api/auth/csrf")
    assert response.status_code == 200
    return response.json()["csrf_token"]


def post_headers(token):
    return {"Origin": ORIGIN, "X-CSRF-Token": token}


def register_customer(client, email="customer@example.com"):
    csrf = get_csrf(client)
    response = client.post(
        "/api/auth/register",
        headers=post_headers(csrf),
        json={
            "email": email,
            "password": PASSWORD,
            "name": "Test Customer",
            "role": "user",
            "city": "Bengaluru",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["csrf_token"]


def register_worker(client, email="worker@example.com"):
    csrf = get_csrf(client)
    response = client.post(
        "/api/auth/register",
        headers=post_headers(csrf),
        json={
            "email": email,
            "password": PASSWORD,
            "name": "Test Professional",
            "role": "worker",
            "city": "Bengaluru",
            "service": "Plumber",
            "experience": "5 years",
            "hourly_rate": 500,
            "about": "Residential plumbing repairs",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["csrf_token"], response.json()["user"]["id"]


def test_csrf_and_public_pages(database_client):
    client, _ = database_client
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/login").status_code == 200
    assert client.get("/worker-login").status_code == 200

    csrf = get_csrf(client)
    missing_origin = client.post(
        "/api/auth/register",
        headers={"X-CSRF-Token": csrf},
        json={"email": "nobody@example.com", "password": PASSWORD, "name": "Nobody", "role": "user", "city": "Bengaluru"},
    )
    assert missing_origin.status_code == 403

    wrong_csrf = client.post(
        "/api/auth/register",
        headers={"Origin": ORIGIN, "X-CSRF-Token": "wrong-token"},
        json={"email": "nobody@example.com", "password": PASSWORD, "name": "Nobody", "role": "user", "city": "Bengaluru"},
    )
    assert wrong_csrf.status_code == 403


def test_registration_login_and_role_separation(database_client, monkeypatch):
    client, test_session = database_client
    csrf = register_customer(client)
    assert client.get("/api/auth/me").json()["role"] == "user"

    duplicate = client.post(
        "/api/auth/register",
        headers=post_headers(csrf),
        json={"email": "customer@example.com", "password": PASSWORD, "name": "Duplicate", "role": "user", "city": "Bengaluru"},
    )
    assert duplicate.status_code == 409

    worker_client = client.__class__(client.app, base_url="http://127.0.0.1")
    with worker_client:
        worker_csrf, worker_id = register_worker(worker_client)
        assert worker_client.get("/api/auth/me").json()["role"] == "worker"
        denied_booking = worker_client.post(
            "/api/bookings",
            headers=post_headers(worker_csrf),
            json={"worker_id": worker_id, "scheduled_date": str(date.today() + timedelta(days=1)), "scheduled_time": "10:00", "address": "12 Test Road", "problem": "Repair a leaking tap"},
        )
        assert denied_booking.status_code == 403

    client.post("/api/auth/logout", headers=post_headers(csrf))
    login_csrf = get_csrf(client)
    login = client.post(
        "/api/auth/login",
        headers=post_headers(login_csrf),
        json={"email": "customer@example.com", "password": PASSWORD},
    )
    assert login.status_code == 200
    assert login.json()["user"]["role"] == "user"

    def record_failure(_db, _keys):
        return None

    monkeypatch.setattr("app.api.auth.record_login_failure", record_failure)
    client.post("/api/auth/logout", headers=post_headers(login.json()["csrf_token"]))
    bad_login_csrf = get_csrf(client)
    bad_login = client.post(
        "/api/auth/login",
        headers=post_headers(bad_login_csrf),
        json={"email": "customer@example.com", "password": "incorrect-password"},
    )
    assert bad_login.status_code == 401
    assert bad_login.json()["detail"] == "Invalid email or password"

    keys = rate_limit_keys("blocked@example.com", "127.0.0.9")
    with test_session() as db:
        db.add(AuthRateLimit(key_hash=keys[0], window_started_at=utcnow(), attempts=8))
        db.commit()
        with pytest.raises(HTTPException) as limited:
            check_login_rate_limit(db, "blocked@example.com", "127.0.0.9")
        assert limited.value.status_code == 429

    statements = []

    class CaptureSession:
        def execute(self, statement):
            statements.append(str(statement.compile(dialect=mysql.dialect())))

        def commit(self):
            return None

    record_login_failure(CaptureSession(), keys)
    assert len(statements) == 2
    assert all("ON DUPLICATE KEY UPDATE" in statement for statement in statements)


def test_job_booking_review_and_admin_approval(database_client):
    customer, test_session = database_client
    customer_csrf = register_customer(customer)
    job_response = customer.post(
        "/api/jobs",
        headers=post_headers(customer_csrf),
        json={
            "title": "Fix kitchen sink",
            "service": "Plumber",
            "description": "The kitchen sink drain is leaking and needs repair.",
            "city": "Bengaluru",
            "address": "12 Private Test Road",
            "budget": 1200,
            "requested_date": str(date.today() + timedelta(days=1)),
            "requested_time": "10:00",
        },
    )
    assert job_response.status_code == 201, job_response.text
    job_id = job_response.json()["id"]

    worker, (worker_csrf, worker_id) = None, (None, None)
    from fastapi.testclient import TestClient
    worker = TestClient(customer.app, base_url="http://127.0.0.1")
    with worker:
        worker_csrf, worker_id = register_worker(worker)
        assert worker.get("/api/jobs/worker-feed").json() == []

        with test_session() as db:
            admin = User(
                name="Test Admin",
                email="admin@example.com",
                password_hash=hash_password(PASSWORD),
                role="admin",
                is_active=True,
            )
            db.add(admin)
            db.commit()
            worker_user_id = admin.id

        admin_client = TestClient(customer.app, base_url="http://127.0.0.1")
        with admin_client:
            admin_csrf = get_csrf(admin_client)
            admin_login = admin_client.post(
                "/api/auth/login",
                headers=post_headers(admin_csrf),
                json={"email": "admin@example.com", "password": PASSWORD},
            )
            assert admin_login.status_code == 200
            assert admin_login.json()["user"]["role"] == "admin"
            pending = admin_client.get("/api/admin/workers/pending")
            assert [row["id"] for row in pending.json()] == [worker_id]
            approval = admin_client.post(
                f"/api/admin/workers/{worker_id}/approve",
                headers=post_headers(admin_login.json()["csrf_token"]),
            )
            assert approval.status_code == 200
            public_workers = admin_client.get("/api/workers")
            assert [row["id"] for row in public_workers.json()] == [worker_id]

            missing_csrf = admin_client.post(f"/api/admin/workers/{worker_id}/suspend")
            assert missing_csrf.status_code == 403

        feed_response = worker.get("/api/jobs/worker-feed")
        assert feed_response.status_code == 200
        assert len(feed_response.json()) == 1
        assert feed_response.json()[0]["address"] is None
        applied = worker.post(
            f"/api/jobs/{job_id}/applications",
            headers=post_headers(worker_csrf),
            json={"message": "I can repair this sink this week."},
        )
        assert applied.status_code == 200
        duplicate_application = worker.post(
            f"/api/jobs/{job_id}/applications",
            headers=post_headers(worker_csrf),
            json={"message": "Applying again."},
        )
        assert duplicate_application.status_code == 409
        assert worker.get(f"/api/jobs/{job_id}/applications").status_code == 403

        applicants = customer.get(f"/api/jobs/{job_id}/applications")
        assert applicants.status_code == 200
        assert applicants.json()[0]["worker_id"] == worker_id

        other_customer = TestClient(customer.app, base_url="http://127.0.0.1")
        with other_customer:
            register_customer(other_customer, "other-customer@example.com")
            assert other_customer.get(f"/api/jobs/{job_id}/applications").status_code == 404

        booking = customer.post(
            "/api/bookings",
            headers=post_headers(customer_csrf),
            json={
                "worker_id": worker_id,
                "scheduled_date": str(date.today() + timedelta(days=1)),
                "scheduled_time": str(time(10, 0)),
                "address": "12 Private Test Road",
                "problem": "Repair a leaking kitchen sink",
            },
        )
        assert booking.status_code == 201, booking.text
        booking_id = booking.json()["id"]

        invalid_transition = worker.patch(
            f"/api/bookings/{booking_id}/status",
            headers=post_headers(worker_csrf),
            json={"status": "completed"},
        )
        assert invalid_transition.status_code == 409
        wrong_role_update = customer.patch(
            f"/api/bookings/{booking_id}/status",
            headers=post_headers(customer_csrf),
            json={"status": "confirmed"},
        )
        assert wrong_role_update.status_code == 403
        premature_review = customer.post(
            f"/api/bookings/{booking_id}/review",
            headers=post_headers(customer_csrf),
            json={"rating": 5, "text": "Too early."},
        )
        assert premature_review.status_code == 409

        confirmed = worker.patch(
            f"/api/bookings/{booking_id}/status",
            headers=post_headers(worker_csrf),
            json={"status": "confirmed"},
        )
        assert confirmed.status_code == 200
        completed = worker.patch(
            f"/api/bookings/{booking_id}/status",
            headers=post_headers(worker_csrf),
            json={"status": "completed"},
        )
        assert completed.status_code == 200
        review = customer.post(
            f"/api/bookings/{booking_id}/review",
            headers=post_headers(customer_csrf),
            json={"rating": 5, "text": "Great repair."},
        )
        assert review.status_code == 201
        duplicate_review = customer.post(
            f"/api/bookings/{booking_id}/review",
            headers=post_headers(customer_csrf),
            json={"rating": 5, "text": "Duplicate."},
        )
        assert duplicate_review.status_code == 409
        public_profile = customer.get(f"/api/workers/{worker_id}")
        assert public_profile.status_code == 200
        assert public_profile.json()["rating"] == 5.0

        second_booking = customer.post(
            "/api/bookings",
            headers=post_headers(customer_csrf),
            json={
                "worker_id": worker_id,
                "scheduled_date": str(date.today() + timedelta(days=2)),
                "scheduled_time": str(time(11, 0)),
                "address": "12 Private Test Road",
                "problem": "Repair another leaking tap",
            },
        )
        assert second_booking.status_code == 201
        cancelled = customer.post(
            f"/api/bookings/{second_booking.json()['id']}/cancel",
            headers=post_headers(customer_csrf),
        )
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "cancelled"

    with test_session() as db:
        db.delete(db.get(User, worker_user_id))
