# Sentry-Like Demo API (with Realistic Production Bugs)

This is a small FastAPI project that **intentionally** contains subtle, production-style bugs
across async, time handling, logging/PII, ORM queries, caching, exception boundaries,
serialization, configuration, regex (ReDoS), floating money math, background jobs,
rate limiting, and security.

> **For testing AI code review tools only. Do not use in production.**

## Quick Start
```bash
python -m venv .venv && source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open: http://127.0.0.1:8000/docs

## Notes
- SQLite DB file: `app.db` (created automatically).
- Many endpoints appear to "work" but hide correctness/perf/security issues.
- See `BUGS.md` for a catalog of seeded bugs.
