# Rentify — FYP-I Milestone
Ammar Khawaja 2112262
Haider Mustafa 2212363
Rentify is a centralized rental marketplace developed for the FYP-I milestone.
This copy intentionally contains only the FYP-I scope:

- Requirements and API foundation
- MySQL database schema and seed data
- User registration, email verification, login, and JWT authentication
- Email-based two-step verification after password login
- Email OTP password reset and location-based listing search
- Home/furniture, electronics, and car rental listing categories
- Listing details, category filtering, text search, and a responsive frontend
- FastAPI REST endpoints with Swagger/OpenAPI documentation
- FYP-I use-case, ERD, architecture, and requirements notes in `docs/`

## Deferred to FYP-II

Car booking, rental duration and date availability, properties/stays, advanced
cross-category filtering, bookings, Rentify Credits and top-ups, payment,
refundable-deposit processing, rental history, and the administration
dashboard are intentionally excluded from this FYP-I milestone. AI-based
recommendations are outside the approved scope. The current database may still
contain older event and stay category rows; the FYP-I API returns furniture,
electronics, and car listings only.

Car daily rates in the sample catalog are indicative Karachi demo prices
benchmarked against publicly listed rental rates, not live quotes. Actual
prices vary by provider, model condition, driver, fuel, mileage, and trip terms;
the displayed deposit amounts are sample data and are not market quotes.

## Technology

- Python 3
- FastAPI and Uvicorn
- MySQL/MariaDB with PyMySQL and parameterized SQL
- HTML, CSS, Bootstrap, and JavaScript
- JWT authentication and bcrypt password hashing
- SMTP email verification with short, plain-text OTP messages

## Local setup

1. Install Python 3.12, MySQL Server, and VS Code.
2. Create a Windows or Linux virtual environment:

   ```bash
   python3 -m venv .venv
   ```

3. Install dependencies, including email validation and the project's test runner:

   ```bash
   .venv/bin/python -m pip install -r requirements.txt
   ```

   On Windows, use `.venv\Scripts\python.exe` instead.

4. Copy `.env.example` to `.env` and set the local MySQL credentials,
   database name, a random `SECRET_KEY` of at least 32 characters, and SMTP
   settings for verification email. `SENDER_EMAIL` must be the same mailbox
   used to authenticate with SMTP. For Gmail, use a Google App Password for
   an account with two-step verification enabled, not the normal account
   password.
5. Execute `sql/schema.sql` in MySQL Workbench or the MySQL client. The script
   creates the `rentify_db` database, three FYP-I categories, and furniture,
   electronics, and car seed listings. It is safe to re-run for adding missing
   seed listings; it does not delete old event/stay data from an existing
   database.
   For an existing database created before password reset support, run this
   one-time migration only if `users.otp_purpose` is not already present:

   ```sql
   ALTER TABLE users ADD COLUMN otp_purpose VARCHAR(32) NULL;
   UPDATE users
   SET otp_purpose = IF(is_verified, 'login', 'signup')
   WHERE otp_code IS NOT NULL AND otp_purpose IS NULL;
   ```

6. Start the server:

   ```bash
   .venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

   On Windows, use:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

Open `http://127.0.0.1:8000` for the marketplace and
`http://127.0.0.1:8000/docs` for the API documentation.

### OTP email troubleshooting

The application sends a short, plain-text, transactional message through the
configured authenticated SMTP account. Inbox placement is ultimately decided
by the recipient's email provider and cannot be guaranteed by application
code. For Gmail recipients, check Spam, mark a legitimate test message as
"Not spam", and add the exact configured sender address to contacts. For a
custom sending domain, configure and verify SPF, DKIM, and DMARC DNS records
with the mail provider. Do not repeatedly resend OTPs while testing; each new
code replaces the previous code.

Run the project's focused checks with:

```bash
.venv/bin/python -m pytest -q
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## FYP-I design and implementation

See [docs/fyp1-design.md](docs/fyp1-design.md) for the FYP-I requirements,
use-case diagram, ER diagram, and architecture diagram. The implementation
uses JWT bearer authentication (including the retained email OTP step), rather
than server-side login sessions.

## FYP-I demonstration checklist

1. Show the project structure and explain the separation between frontend,
   FastAPI backend, database layer, authentication, and static assets.
2. Register a user and complete email verification.
3. Sign in and show that the protected account endpoint requires a token.
4. Browse furniture, electronics, and cars and open listing details.
5. Search for a listing and demonstrate category filtering.
6. Open Swagger UI and explain the listing and authentication endpoints.
7. Show the MySQL tables and the seeded furniture, electronics, and car FYP-I
   data in MySQL Workbench.

## Academic integrity

Keep the commit history and project notes truthful. Explain which parts you
implemented, tested, or learned with assistance. Do not claim that a feature
was independently written if it was not. The full FYP-II features are clearly
marked as deferred in this milestone copy.
