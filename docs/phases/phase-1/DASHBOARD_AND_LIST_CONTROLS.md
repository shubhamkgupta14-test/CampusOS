# Dashboard and list controls

## School dashboard

`GET /api/v1/school/dashboard` requires Global Admin and scopes all queries to the authenticated school. No new tables or migrations are required.

- Counts show active-session students, teachers, classes, sections, subjects and open admissions.
- While any setup step is incomplete, show only the top summary widgets and setup progress. Hide fee/attendance charts, the calendar and result lists until setup is complete; then hide progress and show these analytics.
- Monthly fees show the current calendar month's tuition charges, paid allocations and remaining due within the active academic session. Annual fees show all charges and collections in the active academic session, including Other components. Earlier-session debt is not duplicated into these charts.
- Attendance includes today's recorded Present, Late, Absent and Half-day counts, with Unmarked kept separate. Only active enrolled students in the active session are counted.
- The academic event calendar displays actual session start/end dates, with month navigation, date selection and upcoming dates. Custom event creation is not included.
- Top recorded results show up to five active-session students, ranked by total obtained marks divided by total maximum marks across their recorded assessments. This is a summary of recorded assessments, not an official final merit list.
- Empty sections show an explicit empty state. Monetary totals use the existing fee ledger and decimal amounts.

## Filters and sort

- Search remains visible on applicable pages. A shared filter icon opens a right-side `FilterPanel`, including for modal tables.
- Table headers are labels; sort column and ascending/descending direction live in the panel.
- Multiple choices within one field are combined with OR. Separate filter fields are combined with AND. An empty selection means all values.
- Default active-session and enquiry filters remain in effect when the panel is closed. The icon shows an active selection count.
- Filtering and sorting apply to the complete dataset before pagination. Changes reset pagination; existing per-page options remain.
- Fee Register, Attendance, school lifecycle and timetable filters also use the panel. Attendance and fee collection scopes remain a single session; timetable class/section and fee register class/section/balance support multiple selections.
- Record details continue to use centered modals. The right panel is reserved for list controls, not record details. Close icon, Escape, outside click and Show results close it; focus returns to its trigger.

## Attendance and timetable

- Attendance GET validates `attendance_date` as a date before binding the PostgreSQL query; invalid dates return 422. This prevents comparing the date column against text. No migration is required.
- Attendance defaults to the active, unexpired session. Its context summary stays visible while controls are closed.
- Yesterday's column reads the calendar day preceding the selected attendance date in the same session/class/section. A missing record displays `-`; it never implies Absent.
- Current and previous-day fetches are separate requests for distinct dates. Stale scope responses are ignored. Mark/save controls stay disabled until current-scope records load, preventing a failed load from overwriting recorded attendance with defaults.
- Teacher schedules use a dynamic Days × Time grid with actual lesson time intervals as columns, class/section and subject in each cell, and `-` for free cells.
- Timetable cell teacher rows include only teachers qualified for the selected subject and eligible for the selected class. The current eligible teacher remains first, then available and assigned-elsewhere candidates. Server validation and atomic swap rules remain unchanged.

## Visual changes

- Sidebar branding has a school logo area above the school name. Existing `theme_config.logo_url` can supply the logo; otherwise a school icon is shown. This change does not add an upload workflow.
- Top navigation shows only the page title and smaller user name/role labels. The browser title retains `Page | School`.
- Shared colored statistic cards and Lucide icons are used on school/root dashboards, classes/sections, admissions, fees and timetable.
- Two class widgets count distinct classes and actual sections independently.
- Modal sizes: small 380px, medium 500px, large 780px, extra-large 1000px, constrained by the viewport. Complex timetable editing/generation uses extra-large; record details use large.

## Verification

From backend: `python -m pytest -q`, `python -m ruff check app tests scripts`, and `python -m scripts.verify_attendance`. The attendance verifier uses an isolated transaction, checks reads/all four statuses/repeat saves/optional sections/invalid dates/tenant isolation, then rolls everything back.

From frontend: `npm test`, `npm run build`, `npm run lint`.

Checks cover default scopes, yesterday's attendance without changing today's status, multi-select intersections, filtering before pagination, teacher eligibility, schedule grid, dashboard empty states and monthly/annual figures.
