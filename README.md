# SecondChance Connect (ConvictCode)

Flask app for people with past convictions: profiles, matching, messages, forum,
resources and a support chatbot. See [`CLAUDE.md`](CLAUDE.md) for the code map and
[`connectors.md`](connectors.md) for integrations (kept in sync by `tests/test_connectors.py`).

## Run

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m pytest -q            # 95 tests
python app.py                  # http://localhost:5000
```

## Docker Compose

```bash
SECRET_KEY=$(openssl rand -hex 32) docker compose up --build   # Postgres + gunicorn, http://localhost:5000
docker compose down -v                                         # stop and delete the database volume
```

Set `POSTGRES_PORT` if 5432 is taken. Behind antivirus or a TLS-intercepting proxy:
`docker build --secret id=ca,src=/path/to/ca.crt .`

## Release readiness

Status as of the Dec 8, 2026 sweep, in a clean container with Postgres 16 and no production access or keys.

| Check | Status |
|---|---|
| Authentication and permissions | Fixed and verified on Postgres: registration failed with a 500 because `password_hash` was `VARCHAR(128)` and scrypt hashes are longer. Now register → login → dashboard works; wrong password re-shows the form; signed-out pages redirect to login |
| Database | Fixed: with SQLAlchemy 2.1, `postgresql://` URLs selected psycopg 3 (not installed), so the app couldn't start on Postgres. Tables are created by `db.create_all()`; on startup an existing Postgres `users.password_hash` is widened to 255 if needed (checked against a database left at 128) |
| AI provider fallback | `/api/chat` with no `ANTHROPIC_API_KEY` returns the canned reply. It had no rate limit; now 20/min and 200/day per IP, like login (10/min) and register (10/hour) |
| CI checks | New `tests.yml`: pytest, pip-audit and a Compose job. CodeQL, Defender and the Neon branch workflow already existed |
| Security and dependency scans | `pip-audit`: 0 after removing unused `Pillow` (4 CVEs) and `bcrypt` |
| Docker images | Image builds; Compose serves 200 on `/`, `/resources`, `/forum`, `/login`, `/register`; healthy |
| Backups and restore | **Not verified.** Neon has point-in-time restore; test a branch restore before launch |
| Production health checks | **Not verified** from here |
