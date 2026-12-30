# Python Clean Architecture (FastAPI)

A Python port of the Go template in this repository, using FastAPI, SQLAlchemy and
PostgreSQL, with a React frontend in [`../frontend`](../frontend).

## Run everything with Docker

From the repository root:

```bash
docker compose -f docker-compose.python.yml up --build
```

- Frontend: http://localhost:8080
- Swagger: http://localhost:3000/swagger

## Run locally

Needs Python 3.11+, Node 22+ and PostgreSQL.

```bash
docker run -d --name python-clean-db -p 5432:5432 \
  -e POSTGRES_DB=python_clean_architecture -e POSTGRES_PASSWORD=python-first-api postgres:15

cd python
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
cp env.template .env
python -m src.infrastructure.database.postgres.migration
python -m src.infrastructure.fastapi.main
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173, proxies /api to port 3000
```

Use a fresh database. The tables have the same names as the Go version's, but
different constraints.

## Structure

```
src
 |-config            settings from PYAPP_* variables
 |-domain            entities, errors, and the interfaces the use cases need
 |-usecases          business rules; depends on domain only
 |-interface
    |-handlers       HTTP requests and responses (FastAPI)
    |-repositories   data access (PostgreSQL)
 |-infrastructure    database engine, web server, bcrypt, JWT, composition root
```

Dependencies only point inwards: `infrastructure -> interface -> usecases -> domain`.
`tests/unit/test_architecture.py` fails if an inner layer imports an outer one, or if
`domain` or `usecases` import a framework. Concrete classes are wired together in one
place, `src/infrastructure/fastapi/main.py`.

## API

| Method | Path | Auth |
| --- | --- | --- |
| GET | `/api/v1/` | |
| POST | `/api/v1/users/register` | |
| POST | `/api/v1/users/login` | |
| POST | `/api/v1/users/refresh-token` | |
| POST | `/api/v1/users/logout` | |
| GET, POST | `/api/v1/users/profile` | Bearer |
| GET | `/api/v1/data/{entity}?_page=1&_pageSize=10` | Bearer |
| GET | `/api/v1/data/{entity}/{id}` | Bearer |
| GET | `/api/v1/data/{entity}/describe` | Bearer |

`{entity}` is `users`, `user-tokens` or `user-permissions`. To serve another one, add its
model to `CRUD_MODELS` in `src/interface/repositories/postgres/models.py`.

Errors are always `{"trace_id": "...", "message": "..."}`.

## Tests

```bash
pytest                      # unit tests; the API tests are skipped

# API tests drop and recreate tables, so point them at a throwaway database
TEST_POSTGRES_URL=postgresql://postgres:python-first-api@localhost/test_db pytest
```

## Differences from the Go version

Fixed:

- Refresh tokens use `JWT_REFRESH_EXPIRES`. The Go code uses the access lifetime for both.
- An access token is not accepted as a refresh token, or the other way round.
- `/data` never returns access tokens, refresh tokens or password hashes. In Go, any
  logged-in user can read everyone's tokens from `/data/user-tokens`.
- `total_data` and `total_page` count all rows, not only the current page.
- Login gives the same error for an unknown email and a wrong password.
- A duplicate email returns 409 instead of a 500 carrying the database error, and an
  empty password is rejected.
- Missing records and entities return 404 instead of 400.
- One connection pool is shared, instead of a new one per `/data` request.

Left out:

- MongoDB. No Go model uses it. Supporting it means another `CrudRepositoryProvider`.
- Create, update and delete under `/data`, which are empty stubs without routes in Go.
- The `code` and `message` fields of `/data` responses, which Go never fills in.

Kept, but worth knowing before production use:

- Any logged-in user can read all users and permissions through `/data`. The user's
  permission is loaded on each request, but no rule checks it yet.
- Each user has one session, so logging in again signs out the previous device.
