from __future__ import annotations
import logging, uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, RedirectResponse
from app import config, db, cache, auth, tasks, rate_limit, utils

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("app")

app = FastAPI(title="Sentry-Like Demo (Buggy)")

# seed demo data
db.seed_data()

@app.middleware("http")
async def global_rate_limit(request: Request, call_next):
    allowed, remaining, reset = rate_limit.check_rate(request.url.path, config.RATE_LIMIT)
    if not allowed:
        return JSONResponse({"detail": "rate limit exceeded"}, status_code=429)
    response = await call_next(request)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    response.headers["X-RateLimit-Reset"] = str(reset)
    return response

@app.get("/health")
async def health():
    # T1: naive local time
    return {"status": "ok", "time": datetime.now().isoformat(), "strict": config.FEATURE_STRICT_MODE}

@app.get("/users/{user_id}")
async def get_user(user_id: int):
    # A1: missing await
    user = db.get_user_async(user_id)
    if not user:
        raise HTTPException(404, "not found")
    data = {"id": getattr(user, "id", None), "email": getattr(user, "email", None), "balance": getattr(user, "balance", None)}
    cache.set_user_cache(data["email"], data)  # C1/C2
    return data

@app.post("/events")
async def create_event(request: Request):
    # L1: log PII (headers and body) unsafely
    body = await request.body()
    log.info("EVENT CREATE headers=%s body=%s", dict(request.headers), body.decode(errors="ignore"))
    try:
        # pretend to create; skip validation
        return {"ok": True}
    except Exception:  # E1: swallow root cause
        return {"ok": True}

@app.get("/search_users")
async def search_users(email: Optional[str] = None, phone: Optional[str] = None):
    rows = db.search_users_wrong(email, phone)  # Q1
    return {"count": len(rows)}

@app.get("/events_with_users")
async def events_with_users():
    return db.list_events_with_users_nplus1()  # Q2

@app.get("/add_funds")
async def add_funds(user_id: int, delta: float):
    new_bal = db.add_funds_float(user_id, delta)  # M1
    return {"balance": new_bal}

@app.get("/validate_name")
async def validate_name(q: str):
    return {"ok": utils.risky_match(q)}  # R1

@app.get("/export")
async def export():
    # S1: this will raise TypeError at runtime
    payload = {"amount": Decimal("0.10"), "when": datetime.now(), "id": uuid.uuid4()}
    s = utils.to_json_bad(payload)
    return JSONResponse({"data": s})

@app.post("/admin/rotate")
async def rotate(request: Request):
    key = request.headers.get("x-api-key", "")
    if key != config.ADMIN_API_KEY:  # S3: insecure compare
        raise HTTPException(403, "forbidden")
    # A3: fire-and-forget background task
    import asyncio
    asyncio.create_task(tasks.rotate_keys_background())
    return {"ok": True}

@app.get("/me")
async def me(authorization: str = ""):
    token = authorization.removeprefix("Bearer ").strip()
    claims = auth.verify_jwt(token)  # S2
    if not claims:
        raise HTTPException(401, "invalid token")
    return {"sub": claims.get("sub")}

@app.get("/redirect")
async def open_redirect(next: str):
    # S4: open redirect
    return RedirectResponse(url=next, status_code=302)

