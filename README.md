# TravelAgency

## Database migrations

Run backend commands from `backend/`:

```bash
alembic upgrade head
```

For an existing database whose schema already matches the application models,
mark it as the initial revision:

```bash
alembic stamp 0001_initial_schema
```

Set `DATABASE_URL` before either command to migrate a database other than
`backend/travel_agency.db`. New databases are initialized by `alembic upgrade head`;
the API also runs pending Alembic migrations at startup.

At startup the API automatically adds the standard countries, their directions
and the supported departure cities if they are missing. This fill is
idempotent and does not remove records that were added manually.

## Backend environment

Copy `backend/.env.example` to `backend/.env` and set `AUTH_SECRET_KEY` to a
private random value (`openssl rand -hex 32`). The API loads `backend/.env` on
startup; environment variables already set by the host take precedence. The
template includes the database URL, token lifetimes, cookie settings, and
activation link base URL. Never commit `backend/.env`.

## Destinations API

The destinations directory stores unique country-city pairs:

- `GET /api/destinations/` — list destinations.
- `GET /api/destinations/countries` — list countries and their slugs.
- `GET /api/destinations/{country_slug}/cities` — list cities in a country by slug.
- `POST /api/destinations/` — create a destination with `country`, `city`,
  `country_slug` and `city_slug`.

There are no update or delete operations for destinations.

## Client requests

Run `alembic upgrade head` from `backend/` to add the `client_requests` table.
The authenticated `/api/requests/` endpoints support listing, creating, reading,
updating, and deleting client requests. The employee creating a request is
recorded automatically; its initial status is `Новая`.

Requests require a departure city and store selected countries and destinations
as JSON direction entries (`{"kind":"country","id":1}` or
`{"kind":"destination","id":1}`), optional period dates, optional night and
budget ranges, tourist count, and wishes. Range consistency and field limits
are validated by the API. Country, destination, and departure-city endpoints
accept `search` and `limit` query parameters for autocomplete. The frontend is
available at `/requests`; it supports searching clients and creating a client
without leaving the request form.

## Tours API

Run `alembic upgrade head` from `backend/` to create the tours table. The
`/api/tours/` endpoints provide list, detail, create, update and delete
operations. Tours reference a tour operator and a destination, and meal types
are stored as a list of selected values.

The tour list accepts `search` (tour, hotel, destination, country, or departure
city), `destination_id`, `departure_city_id`, `min_price`, `max_price`, and
`is_available` filters. Results can be sorted with `sort_by=date|price|title`
and `sort_order=asc|desc`; for example,
`/api/tours/?search=море&min_price=50000&sort_by=price&sort_order=asc`.

`commission_percent` is the tour operator commission percentage of the client
price. The API calculates and persists `agency_price` (client price minus the
commission) and `agency_commission` (the commission amount) on create and update;
these calculated values are returned by the API and displayed in the tour form
and list.

## Employee accounts API

Run `alembic upgrade head` from `backend/` to create the employee, role, and
refresh-session tables and seed the four roles. The initial Director account
is created once through `POST /api/auth/setup`. The endpoint is available only
while the employees table is empty, accepts the Director's account details and
password, and immediately signs in the new account. After any employee has
been created, setup is permanently closed.

- `POST /api/auth/setup` — create and sign in the first Director. No invite
  token is required.
- `POST /api/auth/login` — accept `login` and `password`; returns the employee and
  sets HttpOnly `access_token` and `refresh_token` cookies.
- `POST /api/auth/refresh` — rotate the refresh cookie and issue a new access cookie.
- `POST /api/auth/logout` — revoke the refresh session and clear both cookies.
- `GET /api/auth/me` — return the signed-in employee and role.
- `POST /api/auth/activate` — accept `invite_token` and a password of at least 12
  characters; activate the invited employee and set both auth cookies.
- `GET /api/admin/employees` — list employees for administrators and directors.
- `GET /api/admin/roles` — list roles that the signed-in administrator may assign.
- `POST /api/admin/employees` — register an employee without a password. The request
  contains `last_name`, `first_name`, optional `father_name`, `passport_number`,
  `login`, `email`, `phone`, and `role_id`. The response contains the employee
  and an `activation_url` with the one-time token.
- `POST /api/admin/employees/{employee_id}/activation-link` — generate a replacement
  activation link for an inactive employee, invalidating the previous link.
- `POST /api/admin/employees/{employee_id}/block` — deactivate an employee, invalidate
  their pending activation link, and revoke all their sessions. Directors cannot be
  blocked; administrators and directors can only block employees with a lower role.

An authenticated session cannot call `/api/auth/login`, `/api/auth/activate`, or
`/api/auth/setup`; call `/api/auth/logout` first.

Administrators may register either manager role. Directors may also register
Administrators; neither role can create a Director. Passport and phone values
use the existing validation rules. Passwords are Argon2-hashed, invite tokens
are stored as hashes, and refresh tokens are rotated and revocable.

Role access is enforced by the API and reflected in frontend navigation:

- `client_manager` can manage clients, requests, and orders, and read tours and
  tour-operator, country, destination, and departure-city reference data.
- `product_manager` can manage tours, tour operators, and reference records.
- `admin` can manage employee accounts only.
- `director` has access to all application functions.

Configure `AUTH_SECRET_KEY` with a persistent random secret in deployed
environments and `AUTH_COOKIE_SECURE=true` when serving over HTTPS. Employee
activation links use the frontend `/activate` route and are independent of the
API domain. Without `AUTH_SECRET_KEY`, the API generates a temporary
process-local secret and all tokens become invalid after a restart.
`AUTH_COOKIE_SAMESITE` accepts `lax`, `strict`, or `none`; `none` requires
secure cookies.

## Test data

After configuring `backend/.env`, run the seeder from the repository root:

```bash
python backend/seed_data.py
```

The script applies Alembic migrations and creates the demo dataset in the
configured database (or `backend/travel_agency.db` by default). It refuses to
seed application tables that already contain data. To replace the existing
dataset, pass `--reset`; this deletes rows from the application's data tables
before inserting the test records. A different SQLAlchemy database URL can be
selected with `--database-url` or `DATABASE_URL`.

Client and non-director employee profiles are generated randomly on each run,
including gender-matched Russian names, contact details, and passport data.
Employee logins use a Latin surname and initials (for example, `Petrov.PP`),
and their registration timestamps are randomized within the past three years.
The Director is static and configured in `DIRECTOR_DATA` near the top of
`backend/seed_data.py`; the login is derived from the configured name.

The script resolves paths relative to itself, so it can also be called by its
absolute path from another working directory. Operator brands and websites are
real; their INNs and contact details are sample values for testing only.
