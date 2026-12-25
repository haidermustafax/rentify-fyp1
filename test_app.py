from uuid import uuid4
from pathlib import Path

from fastapi.testclient import TestClient

from app import db, email_utils, main


client = TestClient(main.app)


def test_home_page_loads():
    response = client.get("/")
    assert response.status_code == 200
    assert "Rentify" in response.text
    assert 'id="location-search"' in response.text


def test_login_page_loads():
    response = client.get("/login")
    assert response.status_code == 200
    assert "Forgot password?" in response.text
    assert 'id="form-reset-password"' in response.text


def test_fyp1_listing_catalog_is_available():
    response = client.get("/api/listings")
    assert response.status_code == 200
    listings = response.json()
    assert listings
    assert {listing["category_id"] for listing in listings} <= {1, 2, 3}


def test_listing_search_and_category_filter():
    electronics = client.get("/api/listings", params={"category_id": 2})
    assert electronics.status_code == 200
    assert electronics.json()
    assert all(item["category_id"] == 2 for item in electronics.json())

    cars = client.get("/api/listings", params={"category_id": 3})
    assert cars.status_code == 200
    assert cars.json()
    assert all(item["category_id"] == 3 for item in cars.json())
    assert {
        "Toyota Fortuner 2022",
        "Toyota Land Cruiser ZX 2024",
        "Toyota Prado TX 2021",
    } <= {item["title"] for item in cars.json()}
    assert all(item["description"] for item in cars.json())

    search = client.get("/api/listings", params={"search": "PS5"})
    assert search.status_code == 200
    assert any("PS5" in item["title"] for item in search.json())

    location = client.get(
        "/api/listings",
        params={"category_id": 3, "location": "clifton"},
    )
    assert location.status_code == 200
    assert location.json()
    assert all("clifton" in item["location"].lower() for item in location.json())


def test_listing_detail_is_public():
    listing = client.get("/api/listings").json()[0]
    response = client.get(f"/api/listings/{listing['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == listing["id"]


def test_signup_and_mandatory_login_two_step_flow(monkeypatch):
    sent_codes = []
    monkeypatch.setattr(
        main,
        "send_otp_email",
        lambda email, otp_code, purpose: sent_codes.append((email, otp_code, purpose)),
    )
    email = f"rentify-test-{uuid4().hex}@example.com"

    try:
        registration = client.post(
            "/api/auth/register",
            json={
                "full_name": "Rentify API Test",
                "email": email,
                "password": "test-password-123",
            },
        )
        assert registration.status_code == 200
        assert sent_codes[-1][2] == "Sign-Up Verification"

        signup_verification = client.post(
            "/api/auth/verify-signup-otp",
            json={"email": email, "otp_code": sent_codes[-1][1]},
        )
        assert signup_verification.status_code == 200

        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": "test-password-123"},
        )
        assert login.status_code == 200
        assert login.json()["requires_2fa"] is True
        assert "access_token" not in login.json()
        assert sent_codes[-1][2] == "Login Verification"

        login_verification = client.post(
            "/api/auth/verify-login-otp",
            json={"email": email, "otp_code": sent_codes[-1][1]},
        )
        assert login_verification.status_code == 200
        token = login_verification.json()["access_token"]

        current_user = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert current_user.status_code == 200
        assert current_user.json()["email"] == email
    finally:
        connection = db.get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM users WHERE email = %s", (email,))
            connection.commit()
        finally:
            connection.close()


def test_password_reset_uses_expiring_purpose_specific_otp(monkeypatch):
    sent_codes = []
    monkeypatch.setattr(
        main,
        "send_otp_email",
        lambda email, otp_code, purpose: sent_codes.append((email, otp_code, purpose)),
    )
    email = f"rentify-reset-{uuid4().hex}@example.com"
    old_password = "old-password-123"
    new_password = "new-password-456"

    try:
        registration = client.post(
            "/api/auth/register",
            json={
                "full_name": "Password Reset Test",
                "email": email,
                "password": old_password,
            },
        )
        assert registration.status_code == 200
        signup_code = sent_codes[-1][1]
        assert sent_codes[-1][2] == "Sign-Up Verification"
        assert client.post(
            "/api/auth/verify-signup-otp",
            json={"email": email, "otp_code": signup_code},
        ).status_code == 200

        unknown_email_response = client.post(
            "/api/auth/forgot-password",
            json={"email": f"missing-{uuid4().hex}@example.com"},
        )
        reset_request = client.post(
            "/api/auth/forgot-password",
            json={"email": email},
        )
        assert unknown_email_response.status_code == reset_request.status_code == 200
        assert unknown_email_response.json() == reset_request.json()
        assert sent_codes[-1][2] == "Password Reset"
        reset_code = sent_codes[-1][1]

        wrong_purpose = client.post(
            "/api/auth/verify-login-otp",
            json={"email": email, "otp_code": reset_code},
        )
        assert wrong_purpose.status_code == 400

        reset = client.post(
            "/api/auth/reset-password",
            json={
                "email": email,
                "otp_code": reset_code,
                "new_password": new_password,
            },
        )
        assert reset.status_code == 200

        old_login = client.post(
            "/api/auth/login",
            json={"email": email, "password": old_password},
        )
        assert old_login.status_code == 400
        new_login = client.post(
            "/api/auth/login",
            json={"email": email, "password": new_password},
        )
        assert new_login.status_code == 200
        assert new_login.json()["requires_2fa"] is True
    finally:
        connection = db.get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM users WHERE email = %s", (email,))
            connection.commit()
        finally:
            connection.close()


def test_otp_back_action_is_implemented():
    javascript = (Path(__file__).parent / "static" / "js" / "app.js").read_text(
        encoding="utf-8"
    )
    assert "function returnToAuth()" in javascript


def test_otp_email_is_well_formed_and_sent_over_starttls(monkeypatch):
    sent_messages = []
    calls = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            calls.append(("connect", host, port, timeout))

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def ehlo(self):
            calls.append(("ehlo",))

        def starttls(self, context):
            assert context.check_hostname
            calls.append(("starttls",))

        def login(self, username, password):
            assert username == "rentify@example.com"
            assert password == "test-password"
            calls.append(("login",))

        def send_message(self, message, from_addr, to_addrs):
            sent_messages.append(message)
            assert from_addr == "rentify@example.com"
            assert to_addrs == ["user@example.com"]

    monkeypatch.setattr(email_utils, "SENDER_EMAIL", "rentify@example.com")
    monkeypatch.setattr(email_utils, "SENDER_PASSWORD", "test-password")
    monkeypatch.setattr(email_utils.smtplib, "SMTP", FakeSMTP)

    email_utils.send_otp_email(
        "user@example.com",
        "123456",
        "Login Verification",
    )

    message = sent_messages[0]
    assert message["From"] == "Rentify <rentify@example.com>"
    assert message["To"] == "user@example.com"
    assert message["Subject"] == "Your Rentify verification code"
    assert message["Date"]
    assert message["Message-ID"]
    assert "123456" in message.get_content()
    assert "expires in 10 minutes" in message.get_content()
    assert "Do not share it" in message.get_content()
    assert calls.index(("starttls",)) < calls.index(("login",))
