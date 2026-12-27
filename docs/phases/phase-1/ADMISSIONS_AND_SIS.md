# Admissions and Students (Basic bundle)

Session history now follows [Student enrollments and rollover](STUDENT_ENROLLMENTS_AND_ROLLOVER.md). Placement/status live in `student_enrollments`; `students` contains permanent identity only. Earlier references below to placement columns on students describe the pre-refactor implementation. Public student responses remain identity/enrollment projections for existing screens.

## Current workflow (supersedes earlier implementation notes below)

- Statuses: ENQUIRY -> APPLIED -> APPROVED -> ENROLLED, with REJECTED as a terminal state.
- POST `/school/admissions` requires only student_name, target_class_id, guardian_name, guardian_phone. Class must belong to the current school.
- Admission detail modal exposes Convert to Application, Approve, Reject and Enroll Student as appropriate. ENROLLED and REJECTED admissions cannot transition again.
- Enrollment modal selects the active unexpired session, prefills target class and suggests max roll number + 1 within session/class/section. Section is optional. DOB and gender are collected at enrollment.
- Enrollment locks the admission and school rows, validates placement/session/roll number, creates an ID using onboarding year, writes students.admission_id and admission.student_id, and marks ENROLLED in one transaction. Repeating enrollment returns 409. View student profile opens the linked enrolled record.
- Student and attendance section_id are nullable; a student without a section displays `5 -` in the student table. Attendance supports the same no-section group.
- Add Class requires a section; section remains optional for enrollment and when editing a class.
- Expired sessions display Expired instead of Mark active. Activation is also blocked by the backend.
- Dashboard provides top student/teacher/class/open-admission widgets and a horizontal Session -> Classes & sections -> Subjects -> Teachers -> Enrollment progress row.
- Migration 20261227_0007 maps legacy INQUIRY/APPLICATION/DOCUMENT_CHECK statuses, backfills known admission/student links and retains old inquiries without inventing a target class.
- Verify with `python -m scripts.verify_enquiry_flow` (isolated tenant is removed afterwards).
- Deleting an enrolled student clears admission.student_id in the same transaction and preserves the admission's ENROLLED status, original admission number and deletion marker. The admission cannot be enrolled again. Existing attendance is cascade-deleted with the student. The admission detail modal replaces the profile link with Student record deleted. The database verification script covers deletion and admission history retention.
- Editing session/class/section refreshes the roll suggestion to the maximum other student's roll + 1 in that group. Rolls are unique per school/session/class/section, including the no-section group. Edit excludes the current student from conflict checks. School-row locking serializes API edits and enrollment, and partial unique database indexes enforce the same rule. Migration 0008 retains the earliest student at each conflicting roll, renumbers only later conflicts above the group's previous maximum, and preserves all other numbers.

Admissions owns pre-enrollment applications, not student records.
Stages: INQUIRY -> APPLICATION -> DOCUMENT_CHECK -> APPROVED -> ENROLLED.
Approval requires explicit confirmation that documents were checked.

- GET/POST `/school/admissions`: list applications/create inquiry.
- PATCH `/school/admissions/{id}`: advance one stage.
- POST `/school/admissions/{id}/enroll`: validate session/class/section and create the student in the same transaction as marking the application ENROLLED.
- Applications retain a unique `student_id` reference. Repeated enrollment returns 409.
- Students contains enrolled records only. Direct POST `/school/students` returns 409; editing enrolled records remains available.
- Attendance references students. Fees and Certificates must also reference students exclusively when implemented.
- Enrollment IDs use onboarding year, school code, sequence and deterministic Luhn digit.

Run `python -m alembic upgrade head` before using applications.

UI: all row details use centered modals. Table edit/delete icons open confirmation modals. Class and subject creation use Add row inside the main form; there is no separate Add multiple action. Class teacher is displayed in the class table and assigned from Teachers.

Class rows with the same trimmed, case-insensitive class name reuse one class (for example 5/A and 5/B). Existing class/section pairs are skipped so retrying a partially saved class form does not create duplicate records.

Class tables show one row per section (5/A and 5/B separately); missing sections and teachers display `-`. Editing prefills and updates the selected section. Deleting a section row targets that section, not the entire class. Sessions do not open details on row click and expose a Mark active action. Edit icons open forms immediately; confirmation happens on Save. Delete confirmation remains before deletion.

Updated behavior: session row details are enabled again, showing period/status and counts scoped to enrolled students in that session and their linked applications/classes/class teachers. Class details show the selected section's student count, class teacher, available teacher subject assignments, and monitor (`-` until implemented). Clearing an optional section during editing removes that section while retaining the class. Explicit deletion removes the parent class when its last section is removed; referenced student/attendance data blocks deletion with 409 and rolls back the whole change.

Detail titles include the record type: Session 2026-27, Class 5/A, or Class 6. Class teacher/subject assignments use a separate table (Subject, Teacher, Period). The current teacher assignment model exposes class teachers and their subjects; timetable periods are not recorded yet and display `-`.
