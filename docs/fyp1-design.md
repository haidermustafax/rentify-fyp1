# Rentify FYP-I Requirements and Design

## Milestone boundary

This document records the implemented FYP-I milestone from the approved
milestone list. It covers account registration/authentication, furniture,
electronics, and car listings, basic browsing/search, listing details, REST
APIs, and the initial web interface.

Car booking and rental-date management, properties/stays, availability
management, Rentify Credits, payment processing, rental history, and the
administration dashboard are deferred to FYP-II. AI recommendations are not
part of the approved scope. Old category rows may remain in a previously used
database, but the FYP-I API exposes only category IDs 1 (furniture), 2
(electronics), and 3 (car rentals).

## Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | The system shall allow a user to register with a name, valid email address, and password. |
| FR-02 | The system shall store a password hash, not the submitted plain-text password. |
| FR-03 | The system shall send a signup verification code and verify it before marking the account as verified. |
| FR-04 | The system shall require a valid email and password for login and reject unverified accounts. |
| FR-05 | The system shall require a separate email OTP after password validation before issuing a login JWT. |
| FR-06 | The system shall expose the authenticated user's basic account information through a bearer-token-protected endpoint. |
| FR-07 | The system shall return available furniture, electronics, and car listings. |
| FR-08 | The system shall allow a user to browse all listings or filter by one of the three FYP-I categories. |
| FR-09 | The system shall allow a user to search listing title, description, or location. |
| FR-10 | The system shall provide a listing detail page with category, description, daily rate, deposit, location, and image. |

## Non-functional requirements and implementation notes

- **Security:** passwords are hashed with bcrypt; SQL statements use bound
  parameters; the API validates request data with Pydantic; login OTPs expire
  after ten minutes; authenticated account access requires a JWT.
- **Database:** MySQL/MariaDB is accessed through PyMySQL. The application uses
  direct SQL rather than an ORM.
- **Interface:** pages use HTML/Jinja, Bootstrap, CSS, and browser JavaScript.
- **API documentation:** FastAPI publishes an OpenAPI schema and Swagger UI at
  `/docs`.
- **Authentication design clarification:** the proposal says session-based
  authentication, but the existing and retained implementation is JWT bearer
  authentication. This milestone document reflects the actual implementation;
  it does not claim server-side sessions.
- **Limits:** OTP attempt throttling, OTP hashing at rest, and production CORS
  restrictions are not implemented yet and should be considered before a
  production deployment.
- **Email inbox placement:** the application sends a concise plain-text OTP
  message using the configured authenticated SMTP sender and STARTTLS.
  Recipient providers still decide whether a message goes to Inbox or Spam;
  DNS sender authentication and sender reputation cannot be guaranteed by
  application code alone.

## Use-case view

```mermaid
flowchart LR
    visitor[Visitor]
    user[Registered user]

    register([Register account])
    verifyEmail([Verify signup email])
    browse([Browse furniture, electronics, and cars])
    filter([Filter by category])
    search([Search listings])
    details([View listing details])
    login([Submit email and password])
    verifyLogin([Verify login OTP])
    profile([View protected account details])

    visitor --> register
    visitor --> browse
    visitor --> filter
    visitor --> search
    visitor --> details
    visitor --> login
    user --> browse
    user --> filter
    user --> search
    user --> details
    user --> profile
    register -. includes .-> verifyEmail
    login -. includes .-> verifyLogin
```

FYP-I does not include an admin dashboard, booking, rental-date selection,
wallet, or payment use case.

## Entity-relationship diagram

```mermaid
erDiagram
    CATEGORIES ||--o{ LISTINGS : contains

    USERS {
        int id PK
        varchar full_name
        varchar email UK
        varchar password_hash
        enum role
        boolean is_verified
        varchar otp_code
        datetime otp_expires_at
        boolean two_factor_enabled
        timestamp created_at
    }

    CATEGORIES {
        int id PK
        varchar name UK
        varchar slug UK
    }

    LISTINGS {
        int id PK
        int category_id FK
        varchar title
        text description
        decimal price_per_day
        decimal deposit_amount
        varchar location
        boolean is_available
        timestamp created_at
        varchar image_url
    }
```

`USERS` has no FYP-I foreign-key relationship to listings: the current milestone
does not implement seller/listing ownership, booking records, or transactions.
The approved FYP-II schema will need additional entities and relationships.

## Overall architecture

```mermaid
flowchart LR
    browser[Browser: HTML, Bootstrap, CSS, JavaScript]
    pages[FastAPI page routes and Jinja templates]
    api[FastAPI REST API and Pydantic validation]
    auth[Auth services: bcrypt, OTP, JWT]
    dbaccess[PyMySQL parameterized SQL]
    mysql[(MySQL / MariaDB)]
    smtp[SMTP email service]
    assets[Static CSS, JavaScript, and images]

    browser -->|GET pages| pages
    pages --> browser
    browser -->|fetch JSON requests| api
    api --> auth
    auth --> dbaccess
    api --> dbaccess
    dbaccess --> mysql
    auth -->|Signup and login OTP| smtp
    pages --> assets
    assets --> browser
    api -->|JSON responses| browser
```

## Implemented API surface

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/auth/register` | Create a user and send signup OTP |
| `POST` | `/api/auth/verify-signup-otp` | Verify signup and return an access token |
| `POST` | `/api/auth/login` | Validate credentials and send login OTP; does not issue a login token |
| `POST` | `/api/auth/verify-login-otp` | Verify login OTP and issue JWT |
| `GET` | `/api/auth/me` | Return current user; requires a bearer JWT |
| `GET` | `/api/listings` | List/search available furniture, electronics, and cars |
| `GET` | `/api/listings/{listing_id}` | Return details for an FYP-I listing |
