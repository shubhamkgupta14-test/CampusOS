# Certificates, class subjects and three-step admissions

Migration: `python -m alembic upgrade head` applies `20261230_0020`. Existing issued student/teacher documents are copied into certificates with their original details and public numbers; old document URLs delegate to the same store. Existing timetable subjects initialize class/session subject assignments. No seed command is run automatically.

Certificates fields: school_id (cascading), academic_session_id, recipient_type STUDENT/TEACHER, student_id or teacher_id, certificate_type, certificate_no, purpose, snapshot_data JSONB, issued_by, issued_at. Internal sequence/request data guarantees serialized unique school numbers and idempotent retries. Exact recipient and same-school session/enrollment checks are mandatory. Snapshot fields explicitly exclude Aadhaar and credentials. Financial/issued history protects recipients from permanent deletion; deleting a tenant still cascades its records.

- GET `/api/v1/school/certificates`: school-scoped summaries; optional student_id, teacher_id, academic_session_id, recipient_type, certificate_type and search.
- GET `/api/v1/school/certificates/{id}`: saved immutable snapshot for preview/reprint.
- POST `/api/v1/school/certificates`: issue with request_id, recipient, document type, optional session/purpose/assessment/issue_date. Type-specific generation roles; CERTIFICATES module required. No update/delete endpoint.

Supported issue types: BONAFIDE (student or teacher/service), ID_CARD (both), TC (student), REPORT_CARD (student, existing assessment required), EMPLOYMENT_CERTIFICATE (teacher). Browser Print / Save PDF generates from the frozen snapshot; no PDF files/blobs are retained in the DB. Profile history and the central page use these same APIs.

Class subjects APIs: GET `/api/v1/school/setup/classes/subject-assignments?academic_session_id=...`, PUT `/api/v1/school/setup/classes/{id}/subjects` with academic_session_id and subject_ids. Global Admin/Academic Controller edit; scheduled subjects cannot be unassigned. Generation includes all configured class subjects and all class sections, reserves every first period for the class teacher, and retains teacher eligibility/conflict/lunch/daily-weekly rules. Cell edits/swaps/deletions cannot violate the subject set or first-period assignment.

Audit deletion: DELETE `/api/v1/audit-logs?confirmation=DELETE%20LOGS` with existing list filters. Global Admin is always own-school scoped; Root may filter all schools. Confirmation is required and one deletion audit record remains.

Verify: backend `python -m pytest -q`, `python -m scripts.verify_basic_rbac`, `python -m scripts.verify_enquiry_flow`; frontend `npm test`, `npm run build`, `npm run lint`.


Student generation permissions: ID_CARD and BONAFIDE = GLOBAL_ADMIN / OFFICE_CLERK; REPORT_CARD = GLOBAL_ADMIN / ACADEMIC_CONTROLLER; VIEWER = View/Print only. TC and teacher generation remain GLOBAL_ADMIN. The coarse document_issuance write resource is followed by a required type-level FastAPI dependency; the shared service and legacy routes repeat the same guard. No other module permissions are widened.

An optional issue_date is stored as snapshot issued_on; issued_at remains the real creation timestamp. Omitting issue_date remains stable for idempotent retries across days. List summaries return frozen issued_by (name), issue_date, and Details / Purpose (assessment for reports, purpose for certificates, class-section/roll for ID cards). View and Print use GET by certificate ID and never regenerate from the live student record. No additional schema migration is needed for these JSONB fields.
