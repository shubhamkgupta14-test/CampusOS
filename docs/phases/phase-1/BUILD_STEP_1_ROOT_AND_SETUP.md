# Phase 1 — Build Step 1: Root Lifecycle & Basic School Setup

Current student storage: permanent identity is in `students`; session/class/section/roll/status are in `student_enrollments`. Academic Sessions includes Student Promotion / Session Rollover. See [enrollment history and rollover](STUDENT_ENROLLMENTS_AND_ROLLOVER.md) for current schema, endpoints and verification.

**Goal:** Deliver a complete, testable end-to-end flow from **Root** creating a school to **Global Admin** setting up the session, classes, sections, subjects, teachers, and student admissions (operated by Global Admin—no teacher/student/parent portals yet).

Current SIS extension: student rows open `/students/{student_id}`, final enrollment collects grouped family/emergency details, and student session results/remarks and office timetable generation are implemented. [Student profiles and timetable](STUDENT_PROFILES_AND_TIMETABLE.md) defines the current schema/endpoints and supersedes the earlier student-detail-modal specifications below.

## 1. Backend Scope (FastAPI + PostgreSQL + Redis)
- **Core Infrastructure:**
  - `backend/app/core/config.py`: Reads `backend/.env` with zero hardcoded ports. Forces `DEV_FIXED_PASSWORD_ENABLED=false`, `DEV_AUTO_PREFILL_PASSWORD=false`, `FORCE_FIRST_LOGIN_PASSWORD_SET=true`, and `SHOW_ROOT_LOGIN_LINK_ON_SCHOOL_LOGIN=false` whenever `APP_ENV != "development"`.
  - Async PostgreSQL (SQLAlchemy 2.0 + Alembic) and Redis client.
  - Seed script creates default `ROOT` user and master `modules` / `bundles` catalog.
- **Database Tables:**
  - `schools` (`id`, `school_code`, `name`, `status` [`ACTIVE`\|`DISABLED`], `bundle_code`, `theme_config` JSONB, `created_at`)
  - `modules`, `school_modules`
  - `users` (`school_id` NULL for `ROOT`), `roles`, `user_roles`
  - `academic_sessions` (`school_id`, `name`, `start_date`, `end_date`, `is_active`)
  - `classes`, `sections`, `subjects` (all with `school_id ON DELETE CASCADE`)
  - `teachers` (`school_id`, `employee_code`, `full_name`, `email`, `phone`, `subject_ids`/mapping, `assigned_class_section_id`)
  - `students` (`school_id`, `admission_no`, `full_name`, `gender`, `dob`, `guardian_name`, `guardian_phone`, `academic_session_id`, `class_id`, `section_id`, `roll_no`, `status`)

Implementation note: the commercial catalog uses a normalized `bundles` table plus `bundle_modules`. Teacher subjects use the normalized `teacher_subjects` mapping table. All tenant-owned primary records carry a non-null cascading `school_id`; Root users retain `school_id = NULL`.
- **Endpoints:**
  - `POST /api/v1/auth/root/login` (email + password)
  - `POST /api/v1/auth/login` (`school_code` + email + password; blocks login if school is `DISABLED`)
  - `GET /api/v1/auth/me`
  - `POST /api/v1/root/schools` (create school + theme + bundle/modules + initial Global Admin)
  - `GET /api/v1/root/schools` & `GET /api/v1/root/schools/{school_code}`
  - `PATCH /api/v1/root/schools/{school_code}/status` (disable / reactivate school + clear Redis cache)
  - `DELETE /api/v1/root/schools/{school_code}` (cascade-delete school & all tenant rows; never touch `ROOT`)
  - `PATCH /api/v1/school/settings` & `PATCH /api/v1/school/theme` (`GLOBAL_ADMIN` only)
  - CRUD for `academic_sessions` (+ `/activate`), `classes`, `sections`, `subjects`, `teachers`, `students`.

Implemented CRUD route groups are `/api/v1/school/setup/{sessions|classes|sections|subjects}`, `/api/v1/school/teachers`, and `/api/v1/school/students`. Updates use `PUT /{id}` and tenant-safe deletion uses `DELETE /{id}` (or `DELETE /api/v1/school/setup/{resource}/{id}` for core setup).

Automated exit-gate runner: after migration and seeding, run `python -m scripts.verify_step1` from `backend/`. It executes the database-backed flow and removes its `SCH-001` verification tenant.

## 2. Frontend Scope (React + Vite + Modern Slate UI)
- Follow `docs/design-and-theme/DESIGN_SYSTEM.md` strictly (compact buttons, eye toggle on every password field, row-click detail drawers, small modals).
- **Auth Pages:**
  - `/login` — School Login (`School ID`, `Email`, `Password` with eye toggle; shows subtle `"Root Login →"` link **only in development**).
  - `/root/login` — Separate Root Login (`Email`, `Password` with eye toggle).
- **Root Pages:**
  - `/root/dashboard` — Compact KPI cards + recent schools table.
  - `/root/schools` — Schools table + **Create School Wizard** (Basic info + Theme Picker with Live Preview + Bundle selector + Global Admin email).
  - `/root/schools/manage` — **School Lifecycle Page** to **disable/reactivate** or **delete** a selected school (compact confirmation dialog requiring exact `school_code`).
- **Global Admin Pages:**
  - `/dashboard` — Sequential **Onboarding Checklist** (1. Active Session → 2. Classes → 3. Sections → 4. Subjects).
  - `/settings` — Edit school profile & override theme using the shared `<ThemePickerWithPreview/>`.
  - `/sessions`, `/classes`, `/sections`, `/subjects` — Clean `<DataTable/>` + `<RecordDetailDrawer/>` + compact create/edit `<Modal size="md"/>`.
  - `/teachers` — Add/view/edit teachers and assign a Class Teacher to a Class-Section.
  - `/admissions` & `/students` — Admit new student, assign active session + class + section + roll number, view/edit in `<RecordDetailDrawer/>`.

## 3. Step 1 Verification Checklist (Exit Gate)
1. Start backend & frontend via `.env` ports (no hardcoded ports in code).
2. On `/login` in `development`, confirm password autofill + eye toggle work and the dev-only Root link is visible.
3. Log in at `/root/login`, create `SCH-001` with `BASIC` bundle and a theme preset, and invite Global Admin.
4. Log in as Global Admin using `SCH-001`, verify the chosen theme loads, then override the theme in Settings. Refresh and sign in again to confirm persistence. Sidebar/header and browser title show the school name; saving the name updates them immediately. Run `python -m scripts.verify_school_branding` for an isolated API/database persistence check.
5. Complete Session (mark Active) → Class → Section → Subject → Add Teacher (assign as Class Teacher) → Admit Student.
6. Test **Disable School** as Root → confirm Global Admin login is blocked. Reactivate → confirm access returns.
7. Test **Delete School** as Root → confirm `SCH-001` and all its records are deleted while `ROOT` stays intact.


## Current admissions flow: three steps

1. **Enroll**: a compact form stores an admission with `PENDING` status (student name, target class, guardian name/phone; optional gender, date of birth, Aadhaar and address). It creates no student record yet.
2. **Approve**: the admission detail modal has one-click Approve / Reject. Approved requests become `APPROVED`; rejection locks the request.
3. **Final Enrollment**: a `Modal size="md"` preselects the active session and target class, offers an optional section, and suggests an unused roll number. Submit locks the admission and school, creates the permanent student with generated admission number and linked admission ID, creates the session enrollment, and changes status to `FINAL_ENROLLED` in one transaction. Duplicate concurrent submits create one student only. The final detail view links to View Student.

`POST /school/admissions`, `PATCH /school/admissions/{id}`, and `POST /school/admissions/{id}/enroll` enforce this flow. The final request contains placement only; identity is taken from the saved admission. Downstream modules continue to reference students/enrollments. Migration `20261230_0020` maps ENQUIRY/APPLIED to PENDING and ENROLLED to FINAL_ENROLLED without recreating records.

Class subjects are assigned per class/session through `PUT /school/setup/classes/{class_id}/subjects`; all sections share them. The class table includes subject count and its detail modal shows subject-code pills before timetable-derived teacher assignments. Generation requires exactly one class teacher per class/section and sufficient teaching load for that teacher to occupy period 1 on every selected weekday. Cell changes, swaps and deletion preserve this rule.


### School profile setup refinement

Root school creation accepts optional `board_type`, stored in `theme_config`. School Settings stores board, affiliation, address, contact details, logo and login cover; School details and Theme & appearance have separate tabs. On an incomplete Global Admin dashboard, Update school details appears directly above setup progress. Read-only staff branding includes the uploaded logo, board and affiliation without granting Settings access.
