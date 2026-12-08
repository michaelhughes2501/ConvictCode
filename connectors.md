# Connectors

This document describes the data connectors and external integrations used by ConvictCode.

## Database Connector

ConvictCode uses **Flask-SQLAlchemy** to connect to a relational database.

### Configuration

Set the `DATABASE_URL` environment variable in `.env`:

```
DATABASE_URL=sqlite:///felon_dating.db
```

For production, use a PostgreSQL or MySQL URL:

```
DATABASE_URL=postgresql://user:password@host:5432/dbname
```

For Neon specifically, use the `psycopg2` driver and require SSL:

```
DATABASE_URL=postgresql+psycopg2://<user>:<password>@<host>/<db>?sslmode=require
```

The connection is initialised in `app.py`:

```python
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///felon_dating.db')
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'pool_pre_ping': True}
db.init_app(app)
```

`_database_uri()` then rewrites `postgres://` and `postgresql://` URLs to `postgresql+psycopg2://`.
SQLAlchemy 2.1 maps a bare `postgresql://` URL to psycopg 3, which isn't installed, so without
this the app can't start on Postgres.

On startup `db.create_all()` creates missing tables, then `_widen_password_hash()` widens
`users.password_hash` to `VARCHAR(255)` on Postgres databases created when it was 128 characters
(werkzeug scrypt hashes are ~162, so every signup failed). `create_all()` never alters existing
columns, so any other column change needs a manual `ALTER TABLE` or a migration tool.

`pool_pre_ping` checks each pooled connection before use so a Neon compute that scaled to zero and closed the connection doesn't surface as a 500 on the next request.

### Models

| Model | Table | Description |
|---|---|---|
| `User` | `users` | Registered accounts and profile data |
| `Message` | `messages` | Direct messages between users |
| `ForumPost` | `forum_posts` | Community forum posts |
| `ForumComment` | `forum_comments` | Comments on forum posts |
| `Like` | `likes` | User-to-user likes |
| `Match` | `matches` | Mutual like pairings |

All models are defined in `database.py`.

### Schema Initialisation

Tables are created automatically on startup:

```python
with app.app_context():
    db.create_all()
```

---

## Authentication Connector

**Flask-Login** manages session-based authentication.

- Session loading: `load_user(user_id)` in `app.py`
- Password hashing: `werkzeug.security` (`generate_password_hash` / `check_password_hash`)
- `User.password_hash` is `VARCHAR(255)`: werkzeug's default scrypt hashes are ~160 characters, so a 128-character column makes `/register` fail on PostgreSQL. `db.create_all()` does not alter existing tables, so a database created before this change needs a one-off `ALTER TABLE users ALTER COLUMN password_hash TYPE VARCHAR(255);` (PostgreSQL) or `ALTER TABLE users MODIFY password_hash VARCHAR(255) NOT NULL;` (MySQL). SQLite ignores the length and needs nothing.
- Unauthenticated users are redirected to `/login`
- After login, the `?next=` target is only followed when `is_safe_redirect_url()` confirms it points at this host (prevents open redirects); otherwise the user lands on `/dashboard`. The `CSRFError` handler applies the same check to `Referer`.

---

## Environment Configuration

**python-dotenv** loads variables from `.env` at startup.

| Variable | Default | Description |
|---|---|---|
| `SECRET_KEY` | `dev-secret-key-change-in-production` | Flask session signing key |
| `DATABASE_URL` | `sqlite:///felon_dating.db` | Database connection string |
| `HOST` | `0.0.0.0` | Bind address |
| `PORT` | `5000` | Bind port |
| `FLASK_DEBUG` | `0` | Enable debug mode (e.g., `1`, `true`, `yes`, `on`) |

Never commit `.env` to version control — it is listed in `.gitignore`.

---

## CSRF Protection

**Flask-WTF** provides CSRF token validation. Global `CSRFProtect` **is initialised** in `app.py`:

```python
csrf = CSRFProtect(app)
```

This protects **every** POST route by default, including routes that read `request.form` directly (such as `add_comment`) rather than via a `FlaskForm`. The `SECRET_KEY` environment variable is used to sign tokens.

The only exempted route is the JSON chatbot endpoint `/api/chat`, which is decorated with `@csrf.exempt` because it is called via `fetch()` with a JSON body and protected by `@login_required`. A `CSRFError` handler flashes a friendly message and redirects rather than returning a raw 400.

---

## Anthropic Connector

The support chatbot (`POST /api/chat`) uses the **`anthropic`** Python SDK with `ANTHROPIC_API_KEY` from the environment.

- If `ANTHROPIC_API_KEY` is unset, the route returns a canned fallback reply without calling the API.
- `anthropic.APIError` (bad key, rate limit, network) is logged via `app.logger.exception` and the same fallback reply is returned.

---

## Production Server

**Gunicorn** is the recommended WSGI server for production deployments:

```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

---

## Adding a New Connector

1. Install the package and add it to `requirements.txt`.
2. Initialise it in `app.py` after the `Flask` app is created.
3. Add any required environment variables to `.env` and document them in the table above.
