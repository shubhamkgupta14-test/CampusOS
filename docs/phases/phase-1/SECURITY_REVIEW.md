# Basic bundle security review ? 2 January 2027

## Verified boundaries

- FastAPI dependencies enforce module read/write permissions independently of hidden UI controls. Settings/account management remains Global Admin-only; Root cannot edit school operational data.
- Role creation has Basic 1/1 staff slots; existing roles cannot be changed. Live verification covers all six roles, forbidden APIs, concurrent slot attempts, deactivation and cross-school requests.
- Document issuance validates recipient and certificate type for each role. Office has read-only Fees access. Upload privileges do not grant extra certificate privileges.
- Assessment batches are scoped to the student's school/enrollment and exact class/session subject list; invalid or partial batches fail without saving any marks.
- JWT sessions have unique IDs and a database session version. Logout revokes the session in Redis; password changes/resets and deactivation invalidate existing sessions. Password/MFA setup gates school endpoints; MFA skip is development-only. Password confirmation and MFA attempts use Redis limits. Non-development authentication fails closed when rate-limit Redis is unavailable.
- Unsafe browser requests validate Origin/Referer/Fetch Metadata. APIs use HttpOnly session cookies, configured SameSite, production Secure, no-store responses and nosniff headers. Non-upload request bodies are bounded to 4 MB.
- Private attachments are school-scoped, quota-limited, capped at 2 MB/file, and accept validated PDF/PNG/JPEG/WebP only. Client filenames never determine storage paths. Downloads require authentication and use attachment disposition plus sandbox/no-store/nosniff headers. Deletion is confirmed; school removal cleans its bounded storage directory. Uploaded files are not publicly served.
- No PDF blobs are stored in Postgres. Generated certificate snapshots remain frozen and reprints use the saved snapshot.

## Dependency results

- npm audit after updates: **0 reported advisories**.
- OSV scan of 52 installed Python packages: one remaining advisory, **GHSA-rr9w-vmjp-9cg9**, in Pillow 13.0.0; no patched version is listed. It concerns ImageMath divide/mod operations. CampusOS does not import or call ImageMath; upload validation accepts JPEG/PNG/WebP and rejects TIFF. Keep this exception under review and upgrade once a fix is published. [Advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9).
- Updated FastAPI/Starlette, PyJWT, python-multipart, Vitest/jsdom and test tooling to remove the other reported findings. These are point-in-time package scans, not a guarantee against every vulnerability.

## Operational limits

- Attachment type checks do not replace malware scanning. Downloads are private attachments; organizations requiring content inspection should add a scanning service before accepting external documents.
- Use HTTPS, production environment settings and exact trusted CORS origins. Back up Postgres and private document storage together; protect filesystem access and Redis.
- Browser responsive verification uses synthetic fixtures. Live PostgreSQL/API role verification uses isolated temporary schools and removes them; it does not reseed existing school data.


## Completed verification

- Backend: 183 unit/API tests passed; Ruff passed.
- Frontend: 162 suite tests plus the dropdown-option preservation regression passed; ESLint and production TypeScript/Vite build passed.
- Real Chromium: 207 responsive page/modal checks passed at five viewport widths, including all staff dashboards and mobile navigation scroll locking.
- Live PostgreSQL/API checks: `verify_basic_rbac` (all roles, document matrix, uploads, results and session replay), `verify_fees`, `verify_attendance`, and `verify_teacher_profiles_swaps` passed. Each uses isolated schools/transactions and retains no test student/school records.


## Data Migration extension

Global Admin-only migration endpoints use school-scoped setup/identity lookups, an owned active/upcoming target session, explicit model mapping, bounded memory-only multipart/XLSX/CSV parsing and hardened XML support. Commit locks and refreshes the school, revalidates database state, honors enabled academic/student/fees modules and persists one atomic batch plus one aggregate audit entry. Identical concurrent requests replay safely. Staff and Root cannot import. Opening balances use normal fee allocations, receipts and No Dues checks rather than arbitrary editable dues overrides.

The new openpyxl 3.1.5, defusedxml 0.7.1 and et-xmlfile 2.0.0 packages had no OSV advisories at the time of this update. The earlier Pillow exception remains unchanged. See [Data Migration](DATA_MIGRATION.md) for request bounds, field mappings, deployment, acceptance tests and the pre-existing attendance-index drift found by Alembic comparison.
