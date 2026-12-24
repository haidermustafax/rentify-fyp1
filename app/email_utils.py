from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import format_datetime, formataddr, make_msgid
import os
import secrets
import smtplib
import ssl
from dotenv import load_dotenv

load_dotenv()

SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD", "")

def generate_otp() -> str:
    return f"{secrets.randbelow(900000) + 100000}"


def _build_otp_email(to_email: str, otp_code: str, purpose: str) -> EmailMessage:
    message = EmailMessage()
    message["From"] = formataddr(("Rentify", SENDER_EMAIL))
    message["To"] = to_email
    message["Subject"] = "Your Rentify verification code"
    message["Date"] = format_datetime(datetime.now(timezone.utc))
    sender_domain = SENDER_EMAIL.partition("@")[2]
    if sender_domain:
        message["Message-ID"] = make_msgid(domain=sender_domain)

    message.set_content(
        f"""Hello,

You requested a Rentify {purpose.lower()} code.

Your verification code is: {otp_code}

The code expires in 10 minutes. Do not share it with anyone. If you did not
request this code, you can ignore this email.

Rentify
"""
    )
    return message


def send_otp_email(to_email: str, otp_code: str, purpose: str = "Sign-Up Verification"):
    if not SENDER_EMAIL or not SENDER_PASSWORD:
        raise RuntimeError("SMTP is not configured. Set SENDER_EMAIL and SENDER_PASSWORD in .env.")

    message = _build_otp_email(to_email, otp_code, purpose)
    context = ssl.create_default_context()
    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=20) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(message, from_addr=SENDER_EMAIL, to_addrs=[to_email])
