# Admissions and Students (Basic bundle)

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
