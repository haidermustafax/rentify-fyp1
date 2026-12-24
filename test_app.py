from uuid import uuid4
from pathlib import Path

from fastapi.testclient import TestClient

from app import db, email_utils, main


client = TestClient(main.app)


def test_home_page_loads():
    response = client.get("/")
    assert response.status_code == 200
    assert "Rentify" in response.text


def test_login_page_loads():
    assert client.get("/login").status_code == 200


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
