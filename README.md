# Shaadi Venue — Wedding Venue Discovery & Management Platform

A full-stack wedding venue marketplace built with **Python Flask**, **SQLAlchemy ORM**, **Bootstrap 5**, and **Vanilla ES6+ JavaScript**. Customers can discover, filter, compare, and contact wedding venues; venue owners can list and manage properties; and admins moderate listings and users through dedicated role-based dashboards.

> **Repository:** `https://github.com/PriyanshuKumar9925/shaadi-venue-platform.git`  
> **Current Build Status:** **Stages 1–7 Implemented** | **Stages 8–12 Planned**

---

## Table of Contents

- [Project Progress Overview](#project-progress-overview)
- [Tech Stack](#tech-stack)
- [System Architecture](#system-architecture)
- [Folder Structure](#folder-structure)
- [Stage-by-Stage Breakdown (Stages 1–7)](#stage-by-stage-breakdown-stages-17)
- [Database Design & ER Diagram](#database-design--er-diagram)
- [REST API & Page Routes Reference](#rest-api--page-routes-reference)
- [Environment Variables](#environment-variables)
- [Local Setup Guide (Windows PowerShell)](#local-setup-guide-windows-powershell)
- [Security Features](#security-features)
- [Verification Commands](#verification-commands)
- [Upcoming Roadmap (Stages 8–12)](#upcoming-roadmap-stages-812)

---

## Project Progress Overview

| Stage | Module | Status |
|---|---|---|
| Stage 1 | Project architecture, folder structure, ER diagram & 16 SQLAlchemy models | Completed |
| Stage 2 | Flask app factory, config, database connection, Flask-Migrate & seed script | Completed |
| Stage 3 | Authentication, password hashing, session security & user roles | Completed |
| Stage 4 | Customer, Venue Owner & Admin dashboards + moderation APIs | Completed |
| Stage 5 | Venue CRUD management, pricing, facilities & Cloudinary upload helper | Completed |
| Stage 6 | Dynamic venue search, estimated budget calculation, smart filters & pagination | Completed |
| Stage 7 | Venue details page (gallery, map, phone/WhatsApp) & 2–4 venue comparison | Completed |
| Stage 8 | Date/session availability checker & double-booking prevention | Completed |
| Stage 9 | Direct customer inquiry form & owner lead management | In Progress |
| Stage 10 | Premium listing plans (`Normal`, `Premium`, `Premium+`) & Razorpay payments | Planned |
| Stage 11 | Automated `pytest` suite & final security hardening | Planned |
| Stage 12 | Production deployment (Render + Railway MySQL) | Planned |

---

## Tech Stack

- **Backend:** Python 3.12, Flask 3.0.3, Flask Blueprints, REST APIs
- **ORM & Migrations:** Flask-SQLAlchemy 3.1.1, Flask-Migrate 4.0.7 (Alembic)
- **Database:** SQLite for zero-setup local development; MySQL 8.0 (`PyMySQL 1.1.1`) for production
- **Auth & Security:** Flask-Login 0.6.3, Werkzeug 3.0.3 (password hashing), Flask-WTF 1.2.1 (CSRF), Flask-Limiter 3.8.0 (rate limiting), `python-dotenv`
- **Frontend:** Jinja2 templates, HTML5, CSS3 (White, Gold `#c9a227`, and Navy `#0f2544` theme), Bootstrap 5.3.3, Vanilla JavaScript (ES6+ Fetch API, `localStorage`)
- **Integrations:**
  - **Active/Fallback Ready:** Google Maps Embed (uses `GOOGLE_MAPS_API_KEY` when set, otherwise falls back to standard query embed), WhatsApp Click-to-Chat (`wa.me`), Cloudinary (`cloudinary 1.41.0` helper ready for credentials)
  - **Dependencies & Env Placeholders Ready:** Razorpay (`razorpay 1.4.2`), Google Gemini API (`google-generativeai 0.8.3`)
- **Deployment Target:** Gunicorn 23.0.0 on Render + managed MySQL on Railway

---

## System Architecture

The project uses a **Modular Monolith** architecture using the Flask Application Factory pattern (`create_app()`), separating models, blueprints, services, utilities, templates, and static assets:

- **Presentation Layer:** Server-rendered Jinja2 templates paired with modular ES6+ JS (`search.js`, `compare.js`) communicating with Flask REST endpoints via `fetch()`. Temporary comparison selections (2–4 venues) are stored in browser `localStorage`, while the database serves as the single source of truth.
- **Application Layer (Blueprints):**
  - `auth_bp` (`app/routes/auth.py`) — Login, registration, logout, profile management, and audit logs.
  - `dashboard_bp` (`app/routes/dashboard.py`) — Role-gated portals (`/customer/dashboard`, `/owner/dashboard`, `/admin/dashboard`) and admin moderation endpoints.
  - `venues_bp` (`app/routes/venues.py`) — Owner venue creation/editing/deletion, pricing & facility linking, image upload endpoint, and public read APIs.
  - `search_bp` (`app/routes/search.py`) — Home/search page, combined smart filters, estimated budget computation, tier-priority sorting, and pagination.
  - `details_bp` (`app/routes/details.py`) — Full venue profile pages, WhatsApp/Maps links, and side-by-side comparison API.
- **Service Layer (`app/services/`):** Encapsulates external integrations such as Cloudinary media uploads (`media_service.py`).
- **Data Layer (`app/models/`):** 16 normalized (3NF) SQLAlchemy models with foreign keys, cascading deletes, composite indexes, and unique constraints.

---

## Folder Structure

```text
wedding-venue-platform/
├── app/
│   ├── __init__.py                 # Flask app factory, extension & blueprint registration
│   ├── config.py                   # Dev / Testing / Production configuration classes
│   ├── extensions.py               # db, migrate, login_manager, csrf, limiter instances
│   ├── models/
│   │   ├── __init__.py             # Exports all 16 ORM models
│   │   ├── user.py                 # User model
│   │   ├── venue.py                # Venue, media, facilities, pricing, saved, reviews
│   │   ├── booking.py              # Availability, bookings & inquiries
│   │   ├── billing.py              # Listing plans, subscriptions & payments
│   │   └── system.py               # Audit logs
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py                 # Stage 3: Auth pages & REST APIs
│   │   ├── dashboard.py            # Stage 4: Customer, Owner & Admin dashboards
│   │   ├── venues.py               # Stage 5: Venue CRUD & media upload APIs
│   │   ├── search.py               # Stage 6: Search & smart filters
│   │   └── details.py              # Stage 7: Venue detail & comparison
│   ├── services/
│   │   ├── __init__.py
│   │   └── media_service.py        # Cloudinary upload wrapper with graceful fallback
│   ├── utils/
│   │   ├── __init__.py
│   │   └── decorators.py           # @role_required(...) authorization decorator
│   ├── templates/
│   │   ├── base.html               # Shared Bootstrap 5 navy/gold/cream layout
│   │   ├── auth/
│   │   │   ├── login.html
│   │   │   ├── register.html
│   │   │   └── profile.html
│   │   ├── dashboard/
│   │   │   ├── customer.html
│   │   │   ├── owner.html
│   │   │   ├── admin.html
│   │   │   └── venue_form.html
│   │   ├── search/
│   │   │   └── index.html
│   │   └── venues/
│   │       ├── detail.html
│   │       └── compare.html
│   └── static/
│       ├── css/
│       └── js/
│           ├── search.js           # Dynamic filtering, pagination & compare toggle
│           └── compare.js          # localStorage-powered side-by-side comparison table
├── migrations/                     # Alembic / Flask-Migrate schema versions
├── scripts/
│   └── seed.py                     # Idempotent seeder for plans & facilities
├── tests/                          # Reserved for Stage 11 pytest suite
├── .env.example                    # Environment variable template
├── .gitignore                      # Excludes .env, .venv, *.db, instance/, __pycache__
├── requirements.txt                # Python dependencies
├── run.py                          # Local entry point (127.0.0.1:5000)
└── README.md
```

---

## Stage-by-Stage Breakdown (Stages 1–7)

### Stage 1 — Project Architecture & Database Models
- Designed the modular monolith architecture, blueprint layout, and normalized 3NF schema.
- Created all **16 SQLAlchemy models** across `app/models/`:
  - `users` (`User`), `venues` (`Venue`), `venue_images` (`VenueImage`), `venue_videos` (`VenueVideo`), `facilities` (`Facility`), `venue_facilities` (`VenueFacility`), `venue_pricing` (`VenuePricing`), `saved_venues` (`SavedVenue`), `reviews` (`Review`), `venue_availability` (`VenueAvailability`), `bookings` (`Booking`), `inquiries` (`Inquiry`), `listing_plans` (`ListingPlan`), `subscriptions` (`Subscription`), `payments` (`Payment`), `audit_logs` (`AuditLog`).
- Added key integrity rules:
  - Composite unique constraint `(venue_id, event_date, session)` on `venue_availability` to prevent double bookings.
  - Unique constraints on `(venue_id, facility_id)` and `(user_id, venue_id)`.
  - Check constraint `rating >= 1 AND rating <= 5` on `reviews`.
  - Search/filter indexes on `venues(city, is_approved, listing_tier)` and `venues(min_guests, max_guests)`.
  - Budget helper method `VenuePricing.estimate_budget(guest_count, food_type)`.

### Stage 2 — Flask Setup, Database Connection & Seeding
- Configured `DevelopmentConfig`, `TestingConfig`, and `ProductionConfig` in `app/config.py`.
- Configured SQLAlchemy engine pooling (`pool_pre_ping`, `pool_recycle`) for reliable MySQL connections while allowing `sqlite:///wedding_venue.db` locally.
- Initialized extensions (`db`, `migrate`, `login_manager`, `csrf`, `limiter`) inside `app/extensions.py` and wired them inside `create_app()`.
- Added `/health` JSON endpoint to verify live database connectivity.
- Created idempotent `scripts/seed.py` populating:
  - **3 Listing Plans:**
    - `Normal` (`normal`) — ₹0 / 365 days
    - `Premium` (`premium`) — ₹999 / 30 days (priority ranking)
    - `Premium+` (`premium_plus`) — ₹2,999 / 30 days (featured homepage + priority ranking)
  - **12 Venue Facilities:** Parking, Air Conditioning (AC), In-house Catering, Decoration Available, Guest Rooms, Bridal Suite, Valet Parking, DJ & Sound System, Generator Backup, Wi-Fi, Outdoor Lawn, Alcohol Permitted.

### Stage 3 — Authentication & User Roles
- Implemented `@role_required(*allowed_roles)` in `app/utils/decorators.py` supporting both HTML redirects (with flash messages) and JSON `401`/`403` responses for `/api/*` routes.
- Built `auth_bp` with `/login`, `/register`, `/profile`, and `/api/auth/*` endpoints.
- Restricted public registration strictly to `customer` and `owner` roles (preventing admin privilege escalation).
- Added Werkzeug password hashing, login/logout audit logging (`AuditLog`), and Flask-Limiter throttling (`10/min` on registration, `15/min` on login).
- Created the shared Bootstrap 5 layout (`base.html`) and auth templates.

### Stage 4 — Customer, Venue Owner & Admin Dashboards
- Built `dashboard_bp` with role-restricted portals:
  - **Customer Dashboard (`/customer/dashboard`):** Displays saved venue counts, inquiry history table, and bookings.
  - **Venue Owner Dashboard (`/owner/dashboard`):** Displays total/approved venues, new inquiry counts, active plans, and owner venue listing table.
  - **Admin Dashboard (`/admin/dashboard`):** Displays platform KPIs (customers, owners, venues, pending approvals, inquiries, paid revenue), venue approval queue, and user management table.
- Added admin moderation APIs (`PATCH /api/admin/venues/<id>/approve` and `PATCH /api/admin/users/<id>/toggle-active`, preventing admins from deactivating themselves).

### Stage 5 — Venue Management
- Built `venues_bp` with owner HTML forms (`/owner/venues/new`, `/owner/venues/<id>/edit`) and complete CRUD REST endpoints (`/api/venues`, `/api/venues/<id>`, `/api/facilities`).
- Auto-generates unique URL slugs per venue (`_slugify`).
- Newly created venues default to `is_approved=False` until approved by an admin.
- Saves venue pricing (`rental_price`, `veg_plate_price`, `nonveg_plate_price`) and linked facilities (`VenueFacility`) atomically.
- Enforces ownership checks so owners can only edit/delete their own venues (admins can manage any).
- Added `app/services/media_service.py` and `POST /api/venues/<id>/images` for Cloudinary uploads, returning HTTP `503` with a clear configuration message if Cloudinary keys are not set in `.env`.

### Stage 6 — Venue Search & Smart Filters
- Built `search_bp` serving `/` and `/search` plus `GET /api/venues/search`.
- Supports simultaneous filtering across:
  - Keyword (`q` — matches name or description)
  - City (`city`)
  - Expected guest count (`guests` — filters `max_guests >= guests`)
  - Budget range (`min_budget`, `max_budget` — evaluated against `rental_price + guests * veg_plate_price` when guests are entered, otherwise `rental_price`)
  - Space type (`indoor`, `outdoor`, `both`)
  - Minimum parking (`min_parking`) & rooms (`min_rooms`)
  - Feature toggles (`has_ac`, `has_catering`, `has_decoration`)
  - Multiple facility checkboxes (`facilities=slug1,slug2`)
- Sorting options: `featured` (orders `premium_plus` > `premium` > `normal`, newest first), `price_asc`, `price_desc`, `capacity_desc`.
- Server-side pagination (`page`, `per_page` capped at 30) and live Fetch API rendering in `app/static/js/search.js` with `localStorage` comparison toggles.

### Stage 7 — Venue Details & Side-by-Side Comparison
- Built `details_bp` serving:
  - `GET /venues/<id>`: Full venue details page with cover image, photo gallery, video gallery, description, capacity/rooms/parking/AC/catering/decoration highlights, facility badges, pricing summary, Google Maps embed (uses `GOOGLE_MAPS_API_KEY` if configured, or standard embed URL fallback), direct phone link (`tel:`), and pre-filled WhatsApp click-to-chat link (`wa.me`).
  - `GET /compare` and `GET /api/venues/compare?ids=1,2,3`: Dynamic comparison of up to 4 venues pulled live from the database in the user's selected order.
- Added `app/static/js/compare.js` to read/update `compareVenues` in `localStorage`, allowing users to add, remove, and clear venues without login.

---

## Database Design & ER Diagram

```mermaid
erDiagram
    users ||--o{ venues : owns
    users ||--o{ bookings : makes
    users ||--o{ inquiries : submits
    users ||--o{ reviews : writes
    users ||--o{ saved_venues : saves
    users ||--o{ subscriptions : purchases
    users ||--o{ payments : pays
    users ||--o{ audit_logs : triggers

    venues ||--o{ venue_images : has
    venues ||--o{ venue_videos : has
    venues ||--o{ venue_facilities : offers
    facilities ||--o{ venue_facilities : linked_to
    venues ||--o{ venue_pricing : defines
    venues ||--o{ venue_availability : tracks
    venues ||--o{ bookings : hosts
    venues ||--o{ inquiries : receives
    venues ||--o{ reviews : receives
    venues ||--o{ saved_venues : bookmarked_in
    venues ||--o{ subscriptions : promoted_by

    listing_plans ||--o{ subscriptions : governs
    subscriptions ||--o{ payments : settled_by
```

---

## REST API & Page Routes Reference

### System & Public Pages
| Method | Path | Access | Description |
|---|---|---|---|
| `GET` | `/health` | Public | Database connectivity health check |
| `GET` | `/` , `/search` | Public | Venue discovery & smart filters page |
| `GET` | `/venues/<id>` | Public | Venue details page (gallery, map, contact) |
| `GET` | `/compare` | Public | Side-by-side comparison page (2–4 venues) |

### Authentication & Profile
| Method | Path | Access | Description |
|---|---|---|---|
| `GET` | `/login` | Public | Login page |
| `GET` | `/register` | Public | Registration page |
| `GET` | `/profile` | Authenticated | Profile settings page |
| `POST` | `/api/auth/register` | Public (10/min) | Register as `customer` or `owner` |
| `POST` | `/api/auth/login` | Public (15/min) | Authenticate & start session |
| `POST` | `/api/auth/logout` | Authenticated | End session |
| `GET/PUT/PATCH` | `/api/auth/profile` | Authenticated | View or update profile name & phone |

### Dashboards & Admin Moderation
| Method | Path | Access | Description |
|---|---|---|---|
| `GET` | `/customer/dashboard` | `customer` | Saved venues, inquiries & bookings |
| `GET` | `/owner/dashboard` | `owner` | Owner venue stats & listings |
| `GET` | `/admin/dashboard` | `admin` | Platform KPIs, approval queue & users |
| `PATCH` | `/api/admin/venues/<id>/approve` | `admin` | Approve or unapprove a venue |
| `PATCH` | `/api/admin/users/<id>/toggle-active` | `admin` | Activate or disable a user account |

### Venues, Search & Comparison
| Method | Path | Access | Description |
|---|---|---|---|
| `GET` | `/owner/venues/new` | `owner` | Create venue form |
| `GET` | `/owner/venues/<id>/edit` | `owner`, `admin` | Edit venue form |
| `GET` | `/api/facilities` | Public | List seeded venue facilities |
| `GET` | `/api/venues` | Public | List approved, active venues |
| `GET` | `/api/venues/<id>` | Public | Fetch single venue details JSON |
| `POST` | `/api/venues` | `owner` | Create new venue (submitted for approval) |
| `PUT/PATCH` | `/api/venues/<id>` | `owner`, `admin` | Update venue, pricing & facilities |
| `DELETE` | `/api/venues/<id>` | `owner`, `admin` | Delete venue |
| `POST` | `/api/venues/<id>/images` | `owner`, `admin` | Upload venue image via Cloudinary |
| `GET` | `/api/venues/search` | Public | Search, filter, budget-calc, sort & paginate |
| `GET` | `/api/venues/compare?ids=1,2` | Public | Fetch up to 4 venues for comparison |

---

## Environment Variables

Copy `.env.example` to `.env` and populate values as needed. **Never commit `.env` to Git.**

| Variable | Required Now? | Purpose |
|---|---|---|
| `FLASK_APP` | Yes | Entry point (`run.py`) |
| `FLASK_ENV` | Yes | `development`, `testing`, or `production` |
| `SECRET_KEY` | Yes | Random secret for Flask sessions & CSRF |
| `DATABASE_URL` | Yes | `sqlite:///wedding_venue.db` (local) or `mysql+pymysql://...` (MySQL/Railway) |
| `CLOUDINARY_CLOUD_NAME` | Optional (Stage 5) | Needed to enable image uploads |
| `CLOUDINARY_API_KEY` | Optional (Stage 5) | Needed to enable image uploads |
| `CLOUDINARY_API_SECRET` | Optional (Stage 5) | Needed to enable image uploads |
| `GOOGLE_MAPS_API_KEY` | Optional (Stage 7) | Uses Maps Embed API v1 if set; falls back to standard query embed |
| `RAZORPAY_KEY_ID` | Stage 10 | Razorpay checkout key (placeholder) |
| `RAZORPAY_KEY_SECRET` | Stage 10 | Server-side signature verification (placeholder) |
| `GEMINI_API_KEY` | Optional | Optional AI venue recommendations (placeholder) |

---

## Local Setup Guide (Windows PowerShell)

```powershell
# 1. Clone the repository
git clone [https://github.com/PriyanshuKumar9925/shaadi-venue-platform.git](https://github.com/PriyanshuKumar9925/shaadi-venue-platform.git)
cd shaadi-venue-platform

# 2. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4. Create local environment file
Copy-Item .env.example .env

# 5. Configure SQLite for instant local development (no MySQL password needed)
(Get-Content .env) -replace '^DATABASE_URL=.*', 'DATABASE_URL=sqlite:///wedding_venue.db' | Set-Content .env
```

> **Using MySQL locally instead of SQLite?**  
> Create the database (`CREATE DATABASE wedding_venue_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`) and set:  
> `DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/wedding_venue_db`

```powershell
# 6. Run database migrations (if migrations/ already exists, run only 'flask db upgrade')
flask db init
flask db migrate -m "Initial schema for wedding venue marketplace"
flask db upgrade

# 7. Seed listing plans & facilities
python scripts\seed.py

# 8. Create an initial admin account
python -c "from app import create_app; from app.extensions import db; from app.models import User; app = create_app(); app.app_context().push(); u = User.query.filter_by(email='admin@shaadivenue.com').first(); (not u) and (u := User(full_name='Platform Admin', email='admin@shaadivenue.com', role='admin'), u.set_password('Admin@12345'), db.session.add(u), db.session.commit()); print('Admin ready:', u.email)"

# 9. Start the development server
python .\run.py
```

Open `http://127.0.0.1:5000/` in your browser.  
*(Default local admin credentials created by step 8: `admin@shaadivenue.com` / `Admin@12345` — change this before production.)*

---

## Security Features

- Password hashing via Werkzeug (`generate_password_hash` / `check_password_hash`).
- Role-based authorization decorator (`@role_required`) and owner-level resource checks.
- Public registration strictly blocks `role="admin"`.
- Session cookie hardening (`HttpOnly`, `SameSite=Lax`, and `Secure=True` in `ProductionConfig`).
- Parameterized queries via SQLAlchemy ORM (protects against SQL injection).
- Jinja2 auto-escaping (protects against XSS).
- Rate limiting via `Flask-Limiter` (uses in-memory storage locally; Redis recommended for production).
- Global `Flask-WTF` CSRF protection configured (currently `@csrf.exempt` on JSON dev endpoints — full token header integration scheduled for Stage 11).
- Secrets managed exclusively through `.env` (never exposed in frontend code).

---

## Verification Commands

```powershell
# Check all 16 models load
python -c "from app import models; print('Models loaded:', len(models.__all__))"

# List all registered routes (Stages 1-7)
python -c "from app import create_app; app = create_app(); print(sorted([r.rule for r in app.url_map.iter_rules() if r.endpoint != 'static']))"

# Check live server & database health (while run.py is active)
Invoke-RestMethod [http://127.0.0.1:5000/health](http://127.0.0.1:5000/health)
```

---

## Upcoming Roadmap (Stages 8–12)

- **Stage 8 — Availability Checker:** Date/session/guest lookup against `bookings` and `venue_availability`, owner date blocking, and transaction-safe double-booking prevention.
- **Stage 9 — Direct Inquiry System:** Customer inquiry submission form stored in `inquiries`, plus owner lead status tracking (`new`, `contacted`, `converted`, `closed`).
- **Stage 10 — Premium Plans & Razorpay:** Plan upgrade checkout (`Normal` ₹0, `Premium` ₹999, `Premium+` ₹2,999), server-side HMAC-SHA256 verification, subscription activation, expiry tracking, and automatic downgrade to `normal`.
- **Stage 11 — Testing & Security:** Automated `pytest` test suite, CSRF token headers for JSON APIs, and upload/input validation hardening.
- **Stage 12 — Deployment:** Connecting Railway managed MySQL to the Render Gunicorn web service with production environment variables.

---

## Author

**Priyanshu Kumar**  
GitHub: [PriyanshuKumar9925/shaadi-venue-platform](https://github.com/PriyanshuKumar9925/shaadi-venue-platform)