# Teacher profiles, education history and timetable teacher swaps

## Teacher records

- Teacher rows open `/teachers/{teacher_id}`. Tabs: Overview, Experience, Teaching & Schedule, Documents. The edit icon opens the profile's full form; Save asks for confirmation. Existing list search/filter/sort/pagination and delete confirmation remain.
- Grouped creation/edit forms contain identity/contact, employment/qualifications, address/medical/emergency details, teaching eligibility, class-teacher assignment, and repeatable previous jobs. Each previous job records school/organisation, designation, start/end year, subjects and remarks. A missing end year means ongoing; an end before the start is rejected.
- Overview includes a disabled profile-photo area. The same photo area is shown in student Overview. No file upload or image storage is enabled.
- Teaching & Schedule shows eligible classes and subjects plus the current active session's lessons grouped by weekday, including times, periods, subject and class/section. It follows actual timetable assignments and swaps.
- Documents supports basic printable teacher ID cards and employment certificates, saved as immutable snapshots for later reprint. The existing `CERTIFICATES` module and Global Admin role are required. Generation is idempotent by request ID; documents prevent permanent teacher deletion. Document format refinement remains separate work.

## Teaching-class eligibility

- `teachers.eligible_class_ids` stores the selected school class IDs; the UI selects actual classes and displays their names comma-separated. New forms require at least one teaching class. An explicit empty list means no teaching eligibility.
- Eligibility is separate from the teacher's qualified subjects and from their optional class-teacher assignment. All three references are tenant validated. The class-teacher class must be eligible.
- Automatic generation, preferred-teacher generation, direct cell assignment and both sides of a swap enforce subject qualification and teaching-class eligibility.
- Changing a teacher cannot remove classes/subjects that are in use by current active-session lessons; reassign those lessons first. Historical timetables do not block editing current eligibility.
- Migration `20261228_0015` backfills existing teachers with their school's current classes, preserving previous schedules. A null eligibility value remains a compatibility value for old direct integrations; current teacher APIs save explicit lists, and omitted eligibility on an existing teacher update preserves that list. Omitted eligibility on old create requests defaults to current school classes.
- The migration also adds `teachers.profile_data` and `teacher_documents`. Every new tenant record has a non-null cascading `school_id`. Personal profile/experience fields are returned by the detail endpoint rather than the teacher list.

## Student previous education

- `profile.previous_schools` holds repeatable rows: school name, address, class/grade, start/end year and marks/results. Add school and Remove row affect only the selected row. The entire list is optional; years may remain unknown for legacy records.
- Existing single-school fields remain readable and are used as a fallback when the list is absent. Saving the current form stores the list and mirrors its first row to the legacy fields. An explicit empty list stays empty and does not resurrect removed legacy data.
- The same grouped rows are used at final enrollment and when editing an existing profile. Overview displays every saved school separately with its years.

## Timetable teacher table and swaps

- Subject remains selectable; there is no available-teacher dropdown. The modal includes only teachers qualified for the selected subject and eligible for the selected class, ordered as currently assigned teacher, idle teachers, then teachers assigned elsewhere at overlapping times. Ineligible teachers are excluded.
- Rows show assignment status, class/section, subject and time. Idle teachers have an Assign icon. Assigned-elsewhere teachers have a Swap icon, enabled only when a safe two-way exchange is possible. Disabled rows explain the blocking reason.
- A swap requires a currently assigned source teacher. Both lessons keep their own time/class and the other lesson keeps its subject; the source uses the subject selected in the editor. The two teachers must each qualify for the destination subject/class.
- Clock intervals must match exactly. Partial overlaps, additional conflicting lessons, incomplete repeating patterns, or patterns that affect different days reject the swap. Daily-repeating swaps exchange the same two cells across all affected weekdays; weekly swaps affect the selected day.
- Assignment and swap both require confirmation. The server acquires the shared school lock and recomputes eligibility/conflicts before committing. Swaps check the expected source teacher and both slot IDs so stale or repeated requests cannot silently swap teachers back. Both sides save in one transaction; failures leave both schedules unchanged.
- Availability responses retain the old `available`/`unavailable` arrays for compatibility and add ordered `teachers` rows with assignments and `can_assign`/`can_swap` flags. The app uses the table rows.

## Endpoints under `/api/v1`

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/school/teachers/{teacher_id}` | Teacher profile, experience, eligibility and current Days ? Time lessons |
| POST / PUT | `/school/teachers` / `/school/teachers/{teacher_id}` | Save profile and teaching eligibility with existing identity/subject fields |
| GET / POST | `/school/teachers/{teacher_id}/documents` | List/generate teacher document snapshots |
| GET | `/school/teachers/{teacher_id}/documents/{document_id}` | Read an owned printable document |
| GET | `/school/timetable/available-teachers` | Current, idle, busy and ineligible teacher rows for a cell |
| PUT | `/school/timetable/cell/swap` | Atomic, eligibility-checked two-way teacher exchange |

Swap input includes the cell coordinates, selected `subject_id`, requested `teacher_id`, `expected_teacher_id`, `source_slot_id` and `target_slot_id`.

## Seed and verification

The annual RDHS seed now includes complete teacher profiles, two jobs per teacher, class-specific eligibility and two schools per student. Specialists remain eligible for all three sample classes, keeping generation and swap testing useful. Seed previews remain read-only; no automatic reset is performed. Existing `--replace-seeded` safeguards apply.

From backend:

```powershell
python -m alembic upgrade head
python -m pytest -q
python -m scripts.verify_teacher_profiles_swaps
python -m scripts.verify_academic_seed
```

Verification uses isolated schools or rolled-back transactions. It covers history validation, class restrictions, preservation of scheduled qualifications, teacher documents, student school rows, repeat-pattern swaps, stale/concurrent swaps and tenant isolation.
