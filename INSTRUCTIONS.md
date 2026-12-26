# Codex / AI Agent Instructions — Multi-Tenant School ERP

> **Read this file FIRST before writing code, creating migrations, or changing architecture.**

## 1. Documentation Reading Order & Living-Docs Rule
Before implementing any step, read all relevant files in this repository:
1. `INSTRUCTIONS.md` (this file) — Structure, env rules, coding standards, guardrails.
2. `docs/module-summary/MODULES_AND_BUNDLES.md` — Module catalog, Basic / Growth / Full bundles, and add-ons.
3. `docs/role-journey/ROLES_AND_JOURNEY.md` — All roles, boundaries, and end-to-end user journey.
4. `docs/design-and-theme/DESIGN_SYSTEM.md` — Slate SaaS theme, presets, component sizing rules, eye toggle, page-to-component map.
5. `docs/phases/phase-1/BUILD_STEP_1_ROOT_AND_SETUP.md` — Current build target (Step 1).
6. `docs/phases/phase-1/BUILD_STEP_2_ATTENDANCE_FEES_CERTS.md` — Next build target (Step 2).

**Living Document Permission:** While building, you **may update** any document inside `docs/` whenever an endpoint name, schema field, UI component prop, or step dependency is refined—keep docs and code in sync.

## 2. Tech Stack & Monorepo Structure
- **Backend:** FastAPI (Python 3.11+), SQLAlchemy 2.0 (async), Alembic, PostgreSQL(17), Redis(7.4-alpine).
- **Frontend:** React + Vite (TypeScript), Tailwind CSS, `shadcn/ui`, Lucide Icons.
- **Root folder rule:** Keep **NO app libraries or dependencies in the root**—only a lightweight runner such as `concurrently` (optional) and `docker-compose.yml`. All frontend dependencies live in `frontend/package.json`; all backend dependencies live in `backend/requirements.txt` (or `pyproject.toml`).
- **Module-wise (Vertical Slice) Organization:** Organize both `backend/` and `frontend/` **by module**, not by global layer folders.

```text
school-erp/
├── INSTRUCTIONS.md
├── package.json                    # ONLY concurrently scripts to run frontend + backend together (no app deps)
├── docker-compose.yml              # Local PostgreSQL + Redis
├── docs/
│   ├── design-and-theme/
│   │   └── DESIGN_SYSTEM.md
│   ├── module-summary/
│   │   └── MODULES_AND_BUNDLES.md
│   ├── role-journey/
│   │   └── ROLES_AND_JOURNEY.md
│   └── phases/
│       └── phase-1/
│           ├── BUILD_STEP_1_ROOT_AND_SETUP.md
│           └── BUILD_STEP_2_ATTENDANCE_FEES_CERTS.md
├── backend/
│   ├── .env.example                # Well-commented backend env template
│   ├── requirements.txt            # All backend libs live here
│   ├── alembic/
│   └── app/
│       ├── main.py
│       ├── core/                   # config.py, db.py, redis.py, security.py, deps.py
│       ├── shared/                 # base_model.py, pagination.py, exceptions.py, audit.py
│       └── modules/
│           ├── auth/               # router.py, service.py, schemas.py, models.py
│           ├── root/               # schools, bundles, lifecycle (disable/delete)
│           ├── school_settings/    # school profile, theme override
│           ├── core_setup/         # academic_sessions, classes, sections, subjects
│           ├── users/              # teachers, staff, invites
│           ├── admissions/         # student admission, SIS, parent link
│           ├── attendance/         # Build Step 2
│           ├── fees/               # Build Step 2
│           └── certificates/       # Build Step 2
└── frontend/
    ├── .env.example                # Public VITE_* vars ONLY (never put secrets here)
    ├── package.json                # All frontend libs live here
    └── src/
        ├── core/                   # apiClient.ts, AuthContext.tsx, ThemeProvider.tsx, layouts/
        ├── components/ui/          # Button, Input, PasswordInput, DataTable, RecordDetailDrawer, Modal, Badge
        └── modules/
            ├── auth/               # SchoolLoginPage, RootLoginPage, SetPasswordPage, MfaVerifyPage
            ├── root/               # SchoolsPage, CreateSchoolWizard, SchoolLifecyclePage (disable/delete)
            ├── school_settings/    # SchoolProfilePage, AppearancePage
            ├── core_setup/         # OnboardingChecklist, SessionsPage, ClassesPage, SectionsPage, SubjectsPage
            ├── users/              # TeachersPage
            ├── admissions/         # AdmissionsPage, StudentsPage
            ├── attendance/         # Build Step 2
            ├── fees/               # Build Step 2
            └── certificates/       # Build Step 2
```

## 3. Environment File Rules (Strict)
1. **Separate `.env` files:**
   - `backend/.env` — Backend runtime config, DB/Redis URLs, JWT, MFA, dev-convenience flags.
   - `frontend/.env` — Public `VITE_*` variables only (`VITE_API_BASE_URL`, `VITE_APP_ENV`, `VITE_DEV_AUTO_PREFILL_PASSWORD`, `VITE_SHOW_ROOT_LOGIN_LINK`).
   - Every `.env.example` MUST include clear inline comments explaining every variable.
2. **Zero Hardcoded Ports or URLs:** Never hardcode `8000`, `5173`, `localhost:8000`, etc. inside Python or TypeScript source code. Always read `BACKEND_HOST`, `BACKEND_PORT`, `FRONTEND_PORT`, `CORS_ORIGINS`, and `VITE_API_BASE_URL` from `.env`.
3. **Dev-Friendly Flags (Forced Off Outside `development`):**
   - `APP_ENV=development` enables:
     - `DEV_FIXED_PASSWORD_ENABLED=true` (fixed password `DEV_FIXED_PASSWORD` for quick testing)
     - `DEV_AUTO_PREFILL_PASSWORD=true` (prefill password input in UI)
     - `MFA_ENABLED=false` and `MFA_REQUIRED_FOR_ROOT=false` (skip MFA)
     - `FORCE_FIRST_LOGIN_PASSWORD_SET=false` (skip first-time password reset)
     - `SHOW_ROOT_LOGIN_LINK_ON_SCHOOL_LOGIN=true` (show subtle link to `/root/login` on `/login` in dev only)
   - Whenever `APP_ENV` is `test` or `production`, `backend/app/core/config.py` **MUST** override `DEV_FIXED_PASSWORD_ENABLED=false`, `DEV_AUTO_PREFILL_PASSWORD=false`, `FORCE_FIRST_LOGIN_PASSWORD_SET=true`, and `SHOW_ROOT_LOGIN_LINK_ON_SCHOOL_LOGIN=false` on startup.

## 4. Auth & Root Separation Rules
- **Separate Root Login Route:** `/root/login` (`POST /api/v1/auth/root/login`) accepts `email` + `password` only.
- **School Login Route:** `/login` (`POST /api/v1/auth/login`) accepts `school_code` + `email` + `password`.
- **Dev-Only Root Link:** The School Login page may render a subtle `"Root Console →"` link **only** when `VITE_APP_ENV === 'development'` AND `VITE_SHOW_ROOT_LOGIN_LINK === 'true'`. Hidden completely in `test` and `production`.
- **Password Input:** Always use `<PasswordInput />` with an eye show/hide toggle icon inside every password field.
- **Root School Lifecycle Page:** Root has a dedicated page (`/root/schools/manage` or `/root/lifecycle`) to **disable/suspend** a school or **delete** a school (cascading all tenant rows safely while never touching the `ROOT` user).

## 5. Multi-Tenancy & Code Quality
- Every tenant-owned table MUST include `school_id UUID NOT NULL REFERENCES schools(id) ON DELETE CASCADE`.
- Never build UI using raw oversized buttons, huge modals, or giant text—strictly follow `docs/design-and-theme/DESIGN_SYSTEM.md`.
- Build **one step at a time**: finish and verify `BUILD_STEP_1` completely before starting `BUILD_STEP_2`.
