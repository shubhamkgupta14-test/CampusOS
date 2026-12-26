# CampusOS

CampusOS is a multi-tenant school ERP. This branch implements Phase 1, Build Step 1: Root tenant lifecycle and the Global Admin setup journey.

## Local setup

1. Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env`.
2. Start PostgreSQL and Redis with `docker compose up -d`.
3. In `backend/`, create a Python 3.11+ virtual environment and install `requirements.txt`.
4. Run `alembic upgrade head`, then `python -m app.seed`.
5. Start the API with `python -m app.run`.
6. In `frontend/`, run `npm install`, then `npm run dev`.

All bind addresses, ports, origins, and browser API URLs are sourced from the two application `.env` files. Docker host ports are sourced from the root `.env` when overrides are needed.

## Verification

- Backend: `ruff check app tests && pytest`
- Frontend: `npm run build`
