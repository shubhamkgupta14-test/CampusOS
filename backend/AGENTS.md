# Backend Agent Rules (`backend/`)

- Framework: FastAPI + SQLAlchemy 2.0 (async) + Alembic + PostgreSQL + Redis.
- Structure: Place each feature inside `app/modules/<module_name>/` (`router.py`, `service.py`, `schemas.py`, `models.py`).
- Shared core config, DB, Redis, security, and auth dependencies live in `app/core/`.
- Keep all dependencies in `backend/requirements.txt` (never in repo root).
- Keep all env vars in `backend/.env` with clear comments in `backend/.env.example`.
- Never hardcode `8000`, `5432`, `6379`, or CORS origins—read everything from `app/core/config.py`.
- In `app/core/config.py`, force dev convenience flags OFF and strict MFA/first-login password rules ON whenever `APP_ENV != "development"`.
- Every tenant-owned SQLAlchemy model must include `school_id` with `ON DELETE CASCADE`.
- Root cannot delete itself; deleting a school must cascade cleanly and clear its Redis keys.
