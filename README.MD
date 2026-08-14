# Online Cinema API

A REST API for an online cinema platform built with **FastAPI** and **PostgreSQL**. Users can register, browse and search a movie catalog, and manage a personal list of favorite movies.

| Layer                 | Technology                                                  |
|-----------------------|-------------------------------------------------------------|
| Framework             | FastAPI                                                     |
| Database              | PostgreSQL                                                  |
| ORM                   | SQLAlchemy 2.0 (async)                                      |
| Migrations            | Alembic                                                     |
| Validation            | Pydantic v2                                                 |
| Auth                  | JWT (access + refresh)                                      |
| Password hashing      | `passlib` (bcrypt)                                          |
| Email                 | `aiosmtplib` + Jinja2 templates, MailHog (dev SMTP catcher) |
| Dependency management | Poetry                                                      |
| Containerization      | Docker / Docker Compose                                     |
| API docs              | Swagger UI                                                  |
| Testing               | `pytest`, `pytest-asyncio`, in-memory SQLite (`aiosqlite`)  |

## Architecture

Each domain lives in its own module under `src/modules/<name>/` and follows the same **Repository → Service → Router** layering:

- **`models.py`** — SQLAlchemy ORM models.
- **`repository.py`** — Raw database queries (SELECT/INSERT/UPDATE/DELETE), no business logic.
- **`service.py`** — Business logic and validation rules; raises domain-specific exceptions.
- **`schemas.py`** — Pydantic request/response schemas.
- **`router.py`** — FastAPI endpoints; translates domain exceptions into HTTP responses and documents them for Swagger.

Shared, cross-module code lives outside `modules/`:

- **`src/security/`** — JWT creation/decoding (`jwt.py`), the `get_current_user`/`get_email_service` dependencies (`dependencies.py`), password hashing (`passwords.py`), and shared exception classes (`exceptions.py`).
- **`src/core/`** — App configuration (`config.py`).
- **`src/database/`** — DB session/engine setup, Alembic migrations, and local dev seeders.
- **`src/notifications/`** — Email sending service and Jinja2 templates.

## Implemented Features

### 1. User Registration
`POST /users/register/` — Register with email + password. Password strength is validated and stored hashed (bcrypt). Every new user is assigned the default `USER` group and an activation token is generated.

### 2. Account Activation (with email delivery)
`POST /users/activate/` — Activates an account using a token emailed to the user upon registration.
- The activation email is sent asynchronously via `aiosmtplib`, rendered from a Jinja2 HTML template (`src/notifications/templates/activation.html`).
- In the local dev environment, emails are caught by **MailHog** — view them at `http://localhost:8025` instead of a real inbox.
- Activation tokens expire after `ACTIVATION_TOKEN_EXPIRE_MINUTES` (default: 10 minutes).

### 3. Login + JWT Refresh
- `POST /users/login/` — Authenticates by email/password, returns a JWT **access** and **refresh** token pair. Requires an activated account.
- `POST /users/refresh/` — Exchanges a valid refresh token for a new access token.
- Access tokens are short-lived (`ACCESS_TOKEN_EXPIRE_MINUTES`), refresh tokens are longer-lived (`REFRESH_TOKEN_EXPIRE_DAYS`) and persisted server-side so they can be validated/revoked.

### 4. Movie CRUD
Full CRUD for the movie catalog (`/movies/`), including related entities:
- Genres, Directors, Stars (many-to-many with movies) and Certification (many-to-one).
- Enforces the `(name, year, time)` uniqueness constraint from the spec.
- Movie creation/update validates that referenced genre/director/star/certification IDs exist.

### 5. Sort & Filter Movies
`GET /movies/` supports, via query parameters:
- **Pagination** — `page`, `per_page`.
- **Filtering** — by release `year`, and `min_imdb`/`max_imdb` rating range.
- **Sorting** — `ordering` (`price_asc`, `price_desc`, `year_asc`, `year_desc`, `imdb_asc`, `imdb_desc`, `votes_desc`, or default `id_desc`).
- Response includes `prev_page`/`next_page` links that preserve all active query parameters.
- A `(name, year, time)` unique constraint prevents duplicate movies.

### 6. Favorites
Authenticated users can maintain a personal favorites list:
- `POST /favorites/{movie_id}/` — Add a movie to favorites.
- `DELETE /favorites/{movie_id}/` — Remove a movie from favorites.
- `GET /favorites/` — List favorite movies, supporting the **same pagination, filtering, sorting,** as the main catalog and search.
- Requires a valid Bearer access token.
- A `(user_id, movie_id)` unique constraint prevents duplicate favorites.

### 7. Email Notifications
Registration send activation emails through the configured SMTP server using `aiosmtplib`. Email content is rendered from an HTML template and includes a unique account activation link.

## Authentication

Protected endpoints (currently: all of `/favorites/*`) require a Bearer access token:

```
Authorization: Bearer <access_token>
```

Obtain a token pair via `/users/login/`, refresh the access token via `/users/refresh/` once it expires. In Swagger UI, use the **Authorize** button and paste the access token (no `Bearer` prefix needed there).

## Project Structure

```
.
├── .env
├── .env.sample
├── .gitignore
├── .flake8
├── Dockerfile
├── docker-compose-dev.yml
├── poetry.lock
├── pyproject.toml
├── alembic.ini
├── pytest.ini
├── README.MD
└── src
    ├── core/
    │   ├── config.py            # Settings (env-driven)
    │   └── datetime.py          # utc_now/ensure_utc helpers
    ├── database/
    │   ├── base.py
    │   ├── session.py           # AsyncSession / get_db
    │   ├── migrations/          # Alembic migrations
    │   └── seeders/             # Local dev-only data seeders
    ├── modules/
    │   ├── users/               # Registration, Activation, Login, Refresh
    │   ├── movies/              # Movie CRUD, Sort & Filter
    │   └── favorites/           # Favorites
    ├── security/
    │   ├── dependencies.py      # get_current_user, get_email_service
    │   ├── exceptions.py        # Shared domain exceptions
    │   ├── jwt.py               # JWTManager (access/refresh tokens)
    │   ├── passwords.py         # hash_password, verify_password
    │   └── utils.py             # generate_secure_token
    ├── notifications/
    │   ├── email_service.py
    │   └── templates/
    │       └── activation.html
    ├── tests/
    │   ├── conftest.py           # Shared fixtures (SQLite test DB, auth, seeders)
    │   └── test_integration/
    │       ├── test_users.py
    │       ├── test_movies.py
    │       └── test_favorites.py
    └── main.py
```

## Getting Started

### 1. Clone and configure environment

```bash
git clone https://github.com/B0hdanR/online-cinema-api.git
cd online-cinema-api
cp .env.sample .env
```

Key variables in `.env` (see `.env.sample` for the full list):

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Async SQLAlchemy connection string (Postgres) |
| `SECRET_KEY` | App-wide secret |
| `JWT_ACCESS_SECRET_KEY` / `JWT_REFRESH_SECRET_KEY` | Separate signing secrets per token type |
| `ACCESS_TOKEN_EXPIRE_MINUTES` / `REFRESH_TOKEN_EXPIRE_DAYS` / `ACTIVATION_TOKEN_EXPIRE_MINUTES` | Token TTLs |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_FROM` | SMTP settings (defaults point at the local MailHog service) |
| `API_URL` | Base URL used to build links inside emails |

### 2. Run with Docker (recommended)

```bash
docker-compose -f docker-compose-dev.yml up --build
```

This starts:
- **`db`** — PostgreSQL on `localhost:5432`
- **`mailhog`** — SMTP catcher, web UI on `http://localhost:8025`
- **`web`** — the API on `http://localhost:8000`

Migrations are **not** run automatically by Compose — apply them once the `db` container is healthy:

```bash
docker-compose -f docker-compose-dev.yml exec web poetry run alembic upgrade head
```

### 3. Run locally without Docker (Postgres still in Docker)

```bash
docker-compose -f docker-compose-dev.yml up -d db mailhog

poetry install
poetry run alembic upgrade head
poetry run uvicorn src.main:app --reload
```

### 4. (Optional) Seed sample data for manual testing

 If you're running the application with Docker:

```bash
docker-compose -f docker-compose-dev.yml exec web poetry run python -m src.database.seeders.populate
```

 If you're running the application locally outside Docker (step 3 above):

**Important**: Before running the seeder locally, change the DATABASE_URL in .env from the Docker hostname to localhost.
 
```bash
poetry run python -m src.database.seeders.populate
```

Seeds the `USER`/`MODERATOR`/`ADMIN` groups and a small set of sample movies.

### 5. Open the docs

```
http://localhost:8000/docs
```

Every custom endpoint documents its parameters, request/response examples, and possible error responses directly in Swagger.

## Testing
 
The test suite covers Registration, Activation, Login, Refresh, Movie CRUD//Filter/Sort, and Favorites (add/remove/list with pagination, filtering, search and sorting) — both success paths and error cases (validation, auth, not-found, conflict).
 
Tests run against an **isolated in-memory SQLite database**, so no Postgres or MailHog connection is required to run them — real email sending is stubbed too.
 
### Run tests locally

Run the full suite:

```bash
poetry run python -m pytest src/tests/test_integration/ -v
```
 
Or a single module:
 
```bash
poetry run python -m pytest src/tests/test_integration/test_users.py -v
poetry run python -m pytest src/tests/test_integration/test_movies.py -v
poetry run python -m pytest src/tests/test_integration/test_favorites.py -v
```

### Run tests inside Docker

If the development containers are already running:

```bash
docker-compose -f docker-compose-dev.yml exec web poetry run python -m pytest src/tests/test_integration/ -v
```

Or run a specific module:

```bash
docker-compose -f docker-compose-dev.yml exec web poetry run python -m pytest src/tests/test_integration/test_users.py -v
docker-compose -f docker-compose-dev.yml exec web poetry run python -m pytest src/tests/test_integration/test_movies.py -v
docker-compose -f docker-compose-dev.yml exec web poetry run python -m pytest src/tests/test_integration/test_favorites.py -v
```

## Git Workflow

Each feature was developed on its own branch and merged via a pull request:

| PR | Branch                          | Feature                                           |
|----|---------------------------------|---------------------------------------------------|
| #1 | `feature/user-registration`     | User Registration                                 |
| #2 | `feature/account-activation`    | Account Activation                                |
| #3 | `feature/login-jwt`             | Login + Refresh JWT                               |
| #4 | `feature/movie-crud`            | Movie CRUD                                        |
| #5 | `feature/movie-search-filter`   | Sort & Filter Movies                              |
| #6 | `feature/movie-favorites`       | Favorites                                         |
| #7 | `feature/user-email-activation` | Background email delivery + Docker setup          |
| #8 | `feature/tests`                 | Integration test suite (Users, Movies, Favorites) |

Commit messages follow the `type(scope): description` convention, e.g. `feat(favorites): add favorite movie service`.