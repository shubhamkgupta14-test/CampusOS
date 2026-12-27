# Codex Instructions — Multi-Tenant School ERP

> Auto-read by Codex at the start of every task. Read the docs below before writing code.

## 1. Mandatory Reading Order
1. `AGENTS.md` (this file) — Repo layout, env rules, guardrails.
2. `docs/module-summary/MODULES_AND_BUNDLES.md` — Module catalog, Basic / Growth / Full bundles, add-ons.
3. `docs/role-journey/ROLES_AND_JOURNEY.md` — All roles, boundaries, and end-to-end user journey.
4. `docs/design-and-theme/DESIGN_SYSTEM.md` — Modern Slate SaaS theme, presets, compact sizing rules, eye toggle, page-to-component map.
5. `docs/phases/phase-1/BUILD_STEP_1_ROOT_AND_SETUP.md` — Root and setup foundation (Step 1).
6. `docs/phases/phase-1/BUILD_STEP_2_ATTENDANCE_FEES_CERTS.md` — Attendance/enrollment foundation and original roadmap (Step 2).
7. `docs/phases/phase-1/BUILD_STEP_3_BASIC_FEES.md` — Current build target (Step 3): Basic Fees Manager.

**Living Docs Rule:** You may update any file in `docs/` whenever an endpoint, schema field, component prop, or step dependency changes during development—keep code and docs in sync.

## 2. Monorepo & Root Folder Rules
- **Tech Stack:** FastAPI (Python 3.11+, SQLAlchemy 2.0 async, Alembic, PostgreSQL, Redis) + React + Vite (TypeScript, Tailwind CSS, `shadcn/ui`, Lucide Icons).
- **Root dependencies:** Keep **NO app libraries in the root `package.json`**—only `concurrently` (optional dev runner) and `docker-compose.yml`. All backend libs live in `backend/requirements.txt`; all frontend libs live in `frontend/package.json`.
- **Module-wise (vertical slice) folders:** Organize both `backend/app/modules/<name>/` and `frontend/src/modules/<name>/` by feature module, not by global layer folders.

## 3. Environment & Port Rules
- Separate `.env` files: `backend/.env` (backend/DB/Redis/JWT/MFA/dev flags) and `frontend/.env` (public `VITE_*` vars only).
- **Zero hardcoded ports or URLs** in Python or TypeScript source code. Always read from `.env`.
- Dev-friendly flags (`DEV_FIXED_PASSWORD_ENABLED`, `DEV_AUTO_PREFILL_PASSWORD`, `MFA_ENABLED=false`, `FORCE_FIRST_LOGIN_PASSWORD_SET=false`, `SHOW_ROOT_LOGIN_LINK_ON_SCHOOL_LOGIN=true`) work **only** when `APP_ENV=development` and must be forced off/strict in `test` and `production`.

## 4. Auth & Multi-Tenancy Guardrails
- Separate Root login (`/root/login`, email + password only) and School login (`/login`, `school_code` + email + password).
- Show the `"Root Login →"` link on `/login` **only** in `development` mode.
- Every tenant-owned table includes `school_id UUID NOT NULL REFERENCES schools(id) ON DELETE CASCADE`.
- Root has a dedicated School Lifecycle page to **disable/reactivate** or **delete** a school cleanly without touching the `ROOT` user.
- Finish and verify `BUILD_STEP_1` before starting `BUILD_STEP_2`.
