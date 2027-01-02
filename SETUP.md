# CampusOS Setup

## Existing-school Data Migration

1. In `backend`: `python -m pip install -r requirements.txt`.
2. In `backend`: `python -m alembic upgrade head` (`20270102_0025`). Restart both services.
3. Global Admin -> System -> Data Migration -> select active/upcoming session.
4. Download the template, remove examples, fill records and opening dues.
5. Upload workbook or entity files (2 MB each) -> Validate -> fix errors -> Confirm & import.
6. Assign teacher classes/sections and configure session fees. Opening dues are collectable immediately.
7. Verify with `python -m scripts.verify_migration`. No reseeding is needed.

[Import columns and rules](docs/phases/phase-1/DATA_MIGRATION.md)

## Latest update

1. Activate the backend virtual environment.
2. In `backend`: `python -m pip install -r requirements.txt`.
3. In `backend`: `python -m alembic upgrade head` (latest: `20270102_0025`).
4. In the repository root: `npm --prefix frontend ci`.
5. Restart backend and frontend. No reseeding is needed.
6. Private uploaded files: `backend/storage/documents/<school-id>/`. Back up this folder together with Postgres.
7. Optional backend configuration: `DOCUMENT_STORAGE_DIR`, `DOCUMENT_UPLOAD_MAX_MB=2`, `DOCUMENT_STORAGE_QUOTA_MB=500`.
8. Keep Redis running for sessions and sign-in protection. Password resets/deactivation end previous sessions.
9. Backend checks: `python -m pytest -q` and `python -m scripts.verify_basic_rbac`.
10. Frontend checks: `npm --prefix frontend run lint`, `npm --prefix frontend test`, `npm --prefix frontend run build`, then `npm --prefix frontend run test:responsive` (Chrome/Edge required).

Administrator tools update: from `backend`, run `python -m alembic upgrade head` (migration `20261229_0018`). For teacher self-attendance, set the teacher record email to the Class Teacher login email; exactly one record must match. New Audit Logs start recording after this update.

Calendar update: run `python -m alembic upgrade head` from `backend` before starting the updated app. This adds school events and holidays.

## Basic staff users

1. From `backend`, run `python -m alembic upgrade head`.
2. Sign in as Global Admin for the Basic school.
3. Open Settings -> Users.
4. Create an available staff role with name, email and a temporary password.
5. Use the same `/login` page for staff. Follow MFA when required.
6. Use Edit to update name/email, deactivate/reactivate or set a new temporary password. Roles are fixed after creation.
7. A 1/1 slot cannot create another user. Inactive users keep their slots.
8. New-account passwords prefill only in development with the frontend/backend dev flags enabled. Optional password resets remain blank.

Verify all six roles using isolated test schools:

```powershell
python -m scripts.verify_basic_rbac
```

This verification removes its temporary schools and does not reseed existing school data.
## Prerequisites

- Docker Desktop
- Python 3.11+
- Node.js 22.13+ (22.x), 24.x, or 26+
- npm

## 1. Configure environment files

From the repository root:

```powershell
Copy-Item .env.example .env
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

For local development, keep the database password consistent in these files:

- `.env` → `POSTGRES_PASSWORD`
- `backend/.env` → the password inside `DATABASE_URL`

Set these backend values for the default local login:

```env
ROOT_EMAIL=root@campusos.dev
ROOT_PASSWORD=ChangeMe123!
DEV_FIXED_PASSWORD_ENABLED=true
DEV_FIXED_PASSWORD=CampusOS123!
```

## 2. Start PostgreSQL and Redis

```powershell
docker compose up -d
docker compose ps
```

Both services should show `healthy` or `running`.

## 3. Install and prepare the backend

PowerShell:

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m app.seed
```

Command Prompt (`cmd.exe`):

```bat
cd /d D:\Shubham\Personal\CampusOS\backend
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m app.seed
```

You can also run the migration without activating the virtual environment:

```bat
cd /d D:\Shubham\Personal\CampusOS\backend
.venv\Scripts\python.exe -m alembic upgrade head
```

## 4. Start the backend

Keep this terminal open:

```powershell
python -m app.run
```

Backend URL: `http://localhost:8000`

Health check: `http://localhost:8000/health`

## 5. Install and start the frontend

Open a new terminal:

```powershell
Set-Location frontend
npm install
npm run dev
```

Frontend URL: `http://localhost:5173`

## 6. Start backend and frontend together

From the repository root, install the root runner once:

```powershell
npm install
npm run dev
```

This starts both services in one terminal. The backend virtual environment must already exist at `backend/.venv`.

## 7. Development login

Root login:

- URL: `http://localhost:5173/root/login`
- Email: `root@campusos.dev`
- Password: `ChangeMe123!`

Create a school from the Root Console. The development Global Admin password is the value of `DEV_FIXED_PASSWORD` in `backend/.env`.

## 8. Verify Build Step 1

### Optional demo data (run only when you want sample data)

#### Annual academic dataset (current sample)

From `backend`, with migrations applied and `APP_ENV=development`:

```powershell
.\.venv\Scripts\python.exe -m app.seed_academic_demo --replace-seeded
```

- Replaces marked generated demo schools (including RDHS) only; Root and manually created schools are preserved.
- School: `R D H S School`; code: `RDHS`; admin: `demo.admin@rdhs.com`; password: backend `DEV_FIXED_PASSWORD` when enabled.
- All annual seed school account/teacher emails use `@rdhs.com`.
- Sessions: `2025-26` (July 2025–June 2026) and active `2026-27` (July 2026–June 2027).
- Classes: 5, 6, 7; Sections A and B; exactly 6 students per class-section in each session.
- 36 current students; 48 permanent student identities including 12 prior-session pass-outs; 72 enrollment history records.
- 12 teachers, 6 subjects, 68 admissions, weekday attendance and recorded prior-year promotions/pass-outs.
- Teacher profiles include qualifications, joining details, two previous jobs each, and explicit teaching-class eligibility. Class teachers are limited to their class; specialists can teach Classes 5–7.
- Each student has two previous-school rows with years, class and result details.
- Fee structures: tuition ₹150/₹200/₹250 per month for Classes 5/6/7, plus Exam, Books and Sports.
- 48 sample fee receipts. Current register: 6 fully paid, 18 partial, 12 unpaid; includes previous dues.
- 48 complete synthetic student/family profiles; 12 families with 4 siblings each across classes and session history.
- Dummy 12-digit Aadhaar values are test placeholders, not issued government IDs. Includes address, blood group, emergency contact and previous education.
- Academic remarks and subject results for completed half-yearly/annual assessments only; 648 results as of December 2026.
- 6 current class/section timetable plans; 108 conflict-checked lessons. Monday–Friday, 6 periods/day, 09:00 start, 40 minutes/period, with lunch after period 3 for 30 minutes.
- No issued documents initially; generate ID cards, assessment report cards and bonafide certificates from each student’s Documents tab.
- To test another rollover, create a newer session such as `2027-28` first.

Preview without database writes:

```powershell
.\.venv\Scripts\python.exe -m app.seed_academic_demo --preview
```

Without `--replace-seeded`, an existing target demo school is skipped.

Verify the updated seed without retaining test data:

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_academic_seed
```

This uses a temporary school inside a transaction that is always rolled back. To apply the refreshed sample dataset, run the `--replace-seeded` command above explicitly; it resets marked demo schools, including manual additions inside those schools.

If an older theme change removed the seed marker, the reset now recognizes the original generated IDs, including `DEMO-CAMPUS` renamed to `RDHS`. To restore only the marker and keep all existing records:

```powershell
.\.venv\Scripts\python.exe -m app.seed_academic_demo --repair-seed-marker
```

Recovery requires matching school, session, class, student and enrollment IDs. A manually created school with the same name/code is never adopted; use a different `--school-code` for a fresh sample school if verification fails.

#### Older monthly dataset (optional alternative)

From `backend`, with `APP_ENV=development`:

```powershell
python -m alembic upgrade head
python -m app.seed
python -m app.seed_demo --year 2026
```

From the repository root, without activating the virtual environment:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m app.seed_demo --year 2026
```

- School code: `DEMO-MONTHLY`.
- Global Admin: `demo.admin@example.com` at `/login`.
- Password: `DEV_FIXED_PASSWORD` from `backend/.env` when enabled; otherwise the command prints a generated password once.
- One-month sessions: October, November and December 2026; January 2027.
- December is active. January has no enrollments or attendance, ready for rollover.
- 132 students; 396 enrollments across October–December; 8 classes (5–12); 16 sections (A/B); 22 teachers; 6 subjects.
- 152 admissions: 132 enrolled, plus 5 each in Enquiry, Applied, Approved and Rejected.
- Historical attendance includes Present, Late, Absent and Half-day on weekdays up to today's date.
- Includes no-section students and October/November rollover history; December students are unprocessed.
- Re-running skips an existing demo school. Existing schools and Root are unchanged.

Preview counts without any database connection or writes:

```powershell
python -m app.seed_demo --year 2026 --preview
```

Create another independent demo school, or increase the class sizes:

```powershell
python -m app.seed_demo --year 2026 --school-code DEMO-MONTHLY-2 --students-per-section 15
```

Test rollover: Academic Sessions → Student Promotion / Rollover → From December 2026, Class 5, Section A → To January 2027, Class 6, Section A.

### Step 1 verification

With PostgreSQL and Redis running:

```powershell
Set-Location backend
.\.venv\Scripts\Activate.ps1
python -m scripts.verify_step1
```

Expected output:

```text
Build Step 1 exit gate passed
```

## 9. Run checks

### Build Step 3: Basic Fees Manager

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

- Global Admin → Fees → Fee structures.
- Admissions → Fees structure opens the active-session class fee sheet for Print / Save PDF.
- Select session/class; add Monthly tuition and any Other fees (Exam, Books, Sports).
- Fee Register opens on the active session. Select a student row or Collect Fees.
- Look up the student's complete ID, select the session, enter tuition/Other amounts and save.
- Print the receipt or choose Save PDF in the browser print dialog.
- Structures lock after collection. Pay previous dues by selecting the earlier session in the collection modal.
- Demo monthly sessions charge only their own month. Use a Jul–Jun session to test the full 12-month example.

Database-backed verification (creates and removes isolated test tenants):

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_fees
```

### General checks

Backend:

```powershell
Set-Location backend
.\.venv\Scripts\Activate.ps1
python -m ruff check app tests scripts
python -m pytest -q
```

Frontend:

```powershell
Set-Location frontend
npm run lint
npm run build
```

## 10. Profile and MFA

After signing in, open the top-right profile menu and choose `Profile`.

- `General`: update name and email.
- `Notifications`: reserved for a future release.
- `Security`: update password.
- `MFA`: scan the QR code, enter the authenticator code, and save the recovery codes shown after enabling.
- `Skip for now`: leaves MFA disabled and can be reversed from the same page later.
- Profile picture upload is visible but intentionally disabled for now.

## 11. Stop services

```powershell
docker compose down
```

To remove local database and Redis data as well:

```powershell
docker compose down -v
```

## 12. Student profiles and timetable

```powershell
Set-Location backend
python -m alembic upgrade head
python -m scripts.verify_student_records_timetable
```

- Students: click a student row to open the full profile page.
- Admissions: complete placement, then required family and emergency details.
- Timetable: assign subjects to teachers, then Generate school timetable for all class/section groups. Choose Weekly rotation or Daily repeating and configure lunch.
- Click a lesson cell to change its subject or choose an available teacher. Daily repeating edits apply to every school day.
- Print timetable prints the visible class/section grids; select All classes / sections to print the school.
- Documents: generate and print ID cards, assessment report cards and bonafide certificates. Generated copies can be reprinted later.
- Teachers: click a row for Overview, Experience, Teaching & Schedule, and Documents. Select Classes to teach when adding/editing teachers.
- Student and teacher overview pages include a disabled profile photo upload area.
- In timetable cells, use the teacher table to keep/assign a teacher or swap with a teacher assigned elsewhere at the same time. Swaps require eligibility on both sides.
- Verification uses temporary synthetic schools and removes them afterwards.

Teacher profiles and swaps verification:

```powershell
python -m scripts.verify_teacher_profiles_swaps
python -m scripts.verify_attendance
```

## Troubleshooting migration errors

- `No module named alembic`: run the command from `backend`, or use `.venv\Scripts\python.exe` as shown above.
- `No config file 'alembic.ini'`: run the command from the `backend` directory.
- `Connection refused`: start Docker with `docker compose up -d` and check `docker compose ps`.
- `password authentication failed` or `database does not exist`: make sure `.env` and `backend/.env` use the same PostgreSQL database name, username, and password.


After updating this build: run `python -m alembic upgrade head` from backend. Existing admission statuses and issued document history migrate automatically. No reseed is required. Set school address/affiliation in Settings before issuing new certificates.


Current role/attendance update:

- Run `python -m alembic upgrade head` from `backend` (migration `20270102_0022`).
- Restart backend and frontend.
- Recheck teacher teaching sections before assigning newly added sections.
- Set the school board and affiliation in Settings -> School details.
- Role and workflow verification: `python -m scripts.verify_basic_rbac`.
- No reseed is needed.
