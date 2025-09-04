# Bug Catalog

IDs hint at where to look; each is intentionally subtle.

## Async / Concurrency
- **A1** Missing `await` on async DB call in `GET /users/{id}` → inconsistent behavior under load.
- **A2** Blocking I/O (`time.sleep`) inside async DB coroutine (`db.get_user_async`) → event loop stalls.
- **A3** Background task via `asyncio.create_task` is not tracked/cancellable (`/admin/rotate`).

## Time / TZ
- **T1** Naive `datetime.now()` stored & returned (`/health`, model defaults) → DST/UTC drift.

## Logging / PII
- **L1** Logs full `Authorization` header and request bodies in `create_event` → PII leakage.

## ORM / Queries
- **Q1** Python `or` used instead of SQLAlchemy `|` (`/search_users`) → short-circuited filters.
- **Q2** N+1 queries: iterating events to fetch user names lazily (`/events_with_users`).
- **Q3** Missing index on hot column (email).

## Caching
- **C1** Email normalization conflates distinct Unicode emails → cache key collisions.
- **C2** Unbounded cache growth (`cache.py`).

## Exceptions
- **E1** `except Exception` swallows root cause (`/maybe_fail`) and returns 200.

## Serialization
- **S1** `json.dumps` on `Decimal/UUID/datetime` without custom encoder (`/export`) → TypeError at runtime.

## Configuration
- **F1** Env defaults are silently permissive; feature flag inverted (`config.py`).

## Regex / ReDoS
- **R1** Catastrophic regex on user input (`/validate_name`).

## Money
- **M1** Uses `float` for balances & deltas; rounding drift (`/add_funds`).

## Background Jobs
- **B1** "Retry" without idempotency key; duplicate processing in `tasks.py`.

## Rate Limiting
- **RL1** Global counter not per-tenant; burst resets wrong (`rate_limit.py`).

## Security
- **S2** JWT `alg` not enforced; weak signature comparison (`auth.verify_jwt`).
- **S3** Insecure string compare for admin key.
- **S4** Open redirect via `GET /redirect?next=https://evil.com`.
