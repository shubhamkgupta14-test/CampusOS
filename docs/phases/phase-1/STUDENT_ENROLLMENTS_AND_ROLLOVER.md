# Student enrollment history and session rollover

## Storage

- `students` stores permanent identity: school, admission number/link, name, gender, DOB and guardian details.
- `student_enrollments` stores student, session, class, optional section, roll number and status. Each row has its own UUID and tenant school ID.
- Unique `(school_id, student_id, academic_session_id)` prevents duplicate session enrollment. Partial unique indexes enforce roll uniqueness within school/session/class/section, including no-section groups.
- `student_promotion_actions` records each non-skipped decision, batch ID, source enrollment, destination session and optional destination enrollment. A source enrollment can be processed once.
- Migration `20261227_0009` copies every existing student's placement into an enrollment before removing placement columns from students. Identity IDs, admission links, roll numbers, placement values and timestamps are retained. Existing attendance keeps its original session/class/section snapshot and student reference.
- The migration cannot safely downgrade after multiple enrollments exist. Restore a pre-migration backup if a downgrade is required; no history is silently discarded.

## API

- `GET /school/students?academic_session_id=<optional>` returns an identity/enrollment projection, one row per enrollment, with permanent student `id` and distinct `enrollment_id`. Identity is not duplicated in storage.
- `GET /school/students/{id}/enrollments` returns the student's session history, newest session first, including promotion outcomes.
- `PUT /school/students/{id}` updates identity plus the selected existing enrollment. Sending a different session without an enrollment is rejected; use rollover. Placement is locked after a rollover decision or session expiry. Identity changes remain shared across sessions.
- `GET /school/enrollments/roster?session_id=...&class_id=...&section_id=<optional>` returns active source enrollments, including whether each was already processed. Omitted section means the no-section group.
- `POST /school/enrollments/promote`: from_session_id, from_class_id, optional from_section_id, to_session_id, optional to_class_id/to_section_id, roll_mode (`ALPHABETICAL` or `KEEP_EXISTING`), entries (`enrollment_id`, `action`). Destination must be a newer, unexpired session.

## Decisions

| Action | Result |
| --- | --- |
| PROMOTE | New enrollment in the selected destination session/class/section. |
| DETAIN | New enrollment in the destination session, retaining the source class/section. |
| PASS_OUT | Record completion; no destination enrollment. Source history remains unchanged. |
| SKIP | No writes; the enrollment remains eligible for a later batch. |

Alphabetical mode sorts the selected students by name (ID breaks ties) and assigns rolls after the current destination group's maximum. Existing destination students are not renumbered. Keep-existing mode retains source rolls; any collision cancels the entire batch.

The school lock serializes rollover with admission enrollment and student placement edits. Source enrollment rows are locked and validated within the tenant. Destination records and outcome logs are committed together; any validation or database conflict rolls everything back. Neither old enrollment rows nor old attendance are rewritten. Duplicate processing is rejected.

## UI

- Academic Sessions links to `/sessions/rollover`, also shown directly below Sessions in the sidebar.
- Choose From (session/class/section) and To (new session/suggested next class/section).
- Set individual actions or set all unprocessed students; already processed rows are locked to Skip.
- Review counts and confirm once to commit the complete batch, including rows hidden by roster search.
- Student tables show the session alongside class/section and use enrollment IDs as row keys. Student profile modals show session enrollment history and rollover outcomes.
- Dashboard student widgets count distinct permanent student IDs.

## Verification

- `python -m scripts.verify_enquiry_flow`: admission creation and initial enrollment, roll collision checks, student deletion and attendance cleanup.
- `python -m scripts.verify_rollover`: mixed actions, retained and alphabetical rolls, partial-work rollback, tenant isolation, unchanged historical values/timestamps, history edit protection, repeat rejection and historical attendance.
- Both scripts create and remove isolated verification tenants.
