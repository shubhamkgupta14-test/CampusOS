# Design System & Theme Specification — Modern Slate SaaS

## Skeleton Loading System

`frontend/src/components/ui/Skeleton.tsx` is the decorative primitive: `bg-slate-200/70 animate-pulse rounded-md`, with `motion-reduce:animate-none`. It never accepts focus or announces individual placeholders. Its layout wrapper uses one accessible `role="status"`, `aria-busy="true"` and a screen-reader label; no visible raw Loading text.

Keep AppShell mounted through authentication bootstrap and page requests. The sidebar, school branding and 56px header stay in place. Protected outlets must not mount or fetch school data until authentication completes. Render route-aware placeholders inside main content; modal detail placeholders remain inside their existing modal. Skeletons never cover the shell or use a full-screen loading overlay.

The five reusable layouts live in `PageSkeletons.tsx`. They are building blocks with page-specific variants, not one generic placeholder copied everywhere:

| Layout | Actual page compositions |
| --- | --- |
| `DashboardSkeleton role={...}` | Root: four KPI cards and five recent-school rows. Global Admin/Viewer: four KPIs, setup/summary area and chart/calendar footprints. Staff variants: three KPIs, role-specific summary/shortcuts, recent-activity or chart area and calendar in the same two-column grid as loaded content. |
| `TablePageSkeleton columns rows={8}` | Sessions, Classes, Subjects, Teachers, Admissions, Students, Schools, Events, Audit and Data Explorer. Classes adds its two widgets; Admissions adds six status cards; Subjects omits the class widgets. Audit uses its six/seven-column footprint. Explorer includes its table-selector/search form. Inline history/document tables use `header={false}` and their actual column/row counts. |
| `RegisterGridSkeleton variant={...}` | Fees: four widgets and a wide twenty-column register. Attendance: filter footprint, sticky identity column and the selected month's descending day columns. Timetable: its widgets, filter bar and period/day grid. Existing controls stay mounted during region-only refreshes. |
| `FormSettingsSkeleton variant={...}` | Settings/Appearance: bounded two-column h-9 fields, card sections and save bar. Account profile adds its 240px option sidebar. Lifecycle uses its school selector and two lifecycle action cards. Promotion has paired From/To forms with three fields each and a roster footprint. First-login MFA uses the bounded auth variant. |
| `DrawerSkeleton` | Header line, six label/value pairs and footer placeholders. Used in RecordDetailDrawer via `loading`, setup details, fee-sheet previews, receipt/document fetches and timetable-cell teacher lookups. Mutation controls remain unavailable while details are loading. |

Additional feature compositions use the same primitive: `ProfilePageSkeleton` mirrors the student/teacher identity header, tab bar and grouped details; `FeeStructuresSkeleton` mirrors the session selector and full-width class tables; `AttendanceSummarySkeleton` mirrors the month selector, four status widgets, graph and day badges. `RouteSkeleton` selects the appropriate composition during authentication bootstrap.

Match the loaded page's widths, reserved heights, column counts and breakpoints. KPI cards reserve 104px; forms/buttons use h-9; filter fields use h-10; table toolbar footprints distinguish search versus filter-only layouts; table rows reserve compact row height. Use the same rounded-xl containers, borders, padding and grid spans as the real view. Wide grids scroll within the content area and retain sticky identity placeholders. Variable records may expand naturally after loading; do not invent real labels, counts or data inside a skeleton.

Start placeholders before the first blocking request, including dependent lookup requests. Replace them in success and failure paths; a failed request must not leave an infinite skeleton. Preserve ready controls/data during nonblocking work and mutations. Search/filter inputs stay mounted during server-table refreshes. Public sign-in/invitation forms remain usable during optional dev-prefill configuration requests; forms that already have their required data do not need an artificial loading screen. Keep saving/validating labels on the initiating button rather than hiding entered form values.

**Mandatory maintenance rule:** whenever a page or section layout changes, update its matching skeleton in the same change. Review component widths/heights, KPI count, table columns, sidebar width, card ordering and responsive behavior together. New data-dependent UI must ship with its matching skeleton and a delayed-response check where loading affects authentication, interaction or data correctness.

## Navigation and dashboard grids

The school sidebar uses this exact order, filtered by the existing role permissions:

1. OVERVIEW: Dashboard.
2. ACADEMIC SETUP: Sessions, Classes, Subjects, Timetable.
3. PEOPLE & ADMISSIONS: Admissions, Students, Teachers, Promotion / Rollover.
4. DAILY OPERATIONS: Attendance, Events & Holidays.
5. FINANCE: Fees.
6. SYSTEM: Settings, Data Explorer, Audit Logs (Global Admin only).

Omit empty groups. Root retains its separate platform navigation. Sessions remains limited to the responsible roles and the underlying permission matrix is unchanged.

Use a shared `lg:grid-cols-2` content grid for role-dashboard detail cards, with KPI and shortcut rows spanning both columns. Fee Collector's fee chart and calendar share one row; Office Clerk's recent admissions and calendar share one row; Academic Controller's session summary and calendar share one row. Class Teacher's quick-mark shortcuts span the row above the paired attendance chart/calendar. Global Admin/Viewer pair their analytics and calendar cards similarly. Cards stretch to their row height. Single-column stacking is reserved for narrower screens; do not wrap each card in a separate two-column grid that leaves its second column empty.

Role-aware UI: Basic uses six fixed school roles and a shared login/shell. Sidebar links and direct page access follow read permissions. Tables and centered record modals omit Create/Edit/Delete controls without write permission. Read-only attendance uses status labels; read-only fee history hides payment inputs. Settings -> Users is Global Admin only, with five 0/1 or 1/1 role-slot cards, disabled occupied Create slots and confirmed Save for account updates. Each role has a focused dashboard; unauthorized data is also withheld by the API. Staff branding uses `/school/branding`, never Settings. See [Basic RBAC](../phases/phase-1/BASIC_RBAC.md).

Current interaction rule: table row details open a centered Modal, replacing the older drawer specifications below. Sessions have no row-click details and expose Mark active. Table rows expose edit/delete icons; edit opens the form immediately with confirmation on Save, while delete confirms before deletion. Class/subject creation supports repeated form rows using Add row in the same modal. Do not add a separate bulk-create toolbar button.

Student exception: a Students row opens `/students/{student_id}` with Overview, Documents, Academic History, Fees and Assessment Results tabs. Overview uses grouped identity/family/medical/education/sibling cards; Aadhaar remains masked until revealed. Academic history uses session accordions. Assessment Results nests assessment accordions inside sessions, with the current session open. Documents offers generated ID cards, assessment report cards and bonafide certificates with saved history and neutral print layouts. Timetable uses editable lesson/free cells with pencil icons, lunch rows and no period-list table. A two-step school-wide generator configures Daily repeating or Weekly rotation, school-day timing and every class/section's teaching load. Cell editing uses a teacher table with current assignment, idle Assign actions and busy-teacher Swap actions with class/time details; eligibility and conflict errors remain visible. PrintPreview isolates documents and timetable grids from navigation and controls. See [student profiles and timetable](../phases/phase-1/STUDENT_PROFILES_AND_TIMETABLE.md).

Dashboard: use colored statistic cards, recorded fee and attendance donut charts, academic session calendar and recorded-result summaries. During incomplete setup, display only summary widgets and setup progress; hide all analytics, charts, calendar and result lists. Once complete, hide progress and show analytics. Teacher schedules use Days ? Time grids. Complex timetable dialogs use 1000px width, large dialogs 780px; smaller dialogs retain their compact sizes. See [dashboard and list controls](../phases/phase-1/DASHBOARD_AND_LIST_CONTROLS.md).

Teacher exception: a Teachers row opens `/teachers/{teacher_id}` with Overview, Experience, Teaching & Schedule and Documents tabs. Creation/edit groups identity, employment, contact, teaching classes, subjects and repeatable previous jobs. Teaching-class choices use school-class checkboxes and comma-separated summaries. Both student and teacher overviews include a photo placeholder with disabled Upload photo. Previous student schools use Add school rows with start/end years. Teacher documents offer an ID card and employment certificate; layout refinement is deferred. See [teacher profiles and timetable swaps](../phases/phase-1/TEACHER_PROFILES_AND_TIMETABLE_SWAPS.md).

List controls are now defined by [dashboard and list controls](../phases/phase-1/DASHBOARD_AND_LIST_CONTROLS.md). Search stays inline; common filters sit inline and a filter icon opens a right-side panel for additional multi-select filters. Apply commits filter drafts. Table headings toggle ascending/descending sorting. Record details remain centered modals. DataTable includes case-insensitive multi-word search, applicable exact-match filters, header sorting by column/direction, result count, Clear, and a no-matches state. Natural sorting orders Class 2 before Class 10. Rendered names are used for lookup columns; UUIDs are not filter labels. Column `value`, `filter`, `sortable` and table `filters` configure behavior; multi-value filters support teacher subjects. Student filters include session/class/section/status; admissions include target class/stage; teachers include class/section/subject; schools include status/bundle/invitation; classes include class/section; sessions include session/status. School lifecycle has search/status controls and an alphabetical school list. Root school lists load all API pages before local filtering. Attendance search/status/sort affects displayed rows only; saving includes the complete selected session/class/section roster to preserve hidden entries.

Pagination: record lists use the shared `Pagination` footer and `usePagination` hook with 10 records per page by default and 10 / 25 / 50 / 100 choices. Show the current record range, filtered total, current/total pages and First/Previous/Next/Last controls. Filter and sort the complete dataset before slicing a page; search/filter/sort or page-size changes return to page one. Clamp the page after deletions and disable navigation at boundaries, including empty results. `DataTable.paginationKey` resets paging when an external scope such as the selected fee-structure session changes. Attendance choices and promotion actions stay in the full roster state across pages; attendance saves include all scoped students; promotion commits only selected students. Fee Register totals include all filtered rows. The same footer covers shared tables (including modal record lists), Attendance and Fee Register. Printable receipts and fee-structure documents remain complete and unpaginated.


Basic Fees: `/fees` uses a dedicated horizontally scrolling register with a sticky header and opaque sticky ID/Name columns. Default active-session scope, student search, class/section/balance filters, sorting and filtered total widgets remain compact. All currency uses INR and `tabular-nums`; emerald indicates paid, amber partial, rose outstanding. Monthly columns remain Jul–Jun, with `-` outside the session dates. Row clicks open centered all-session history/collection modals. Fee structures live at `/fees/structures`. Receipts use the compact large modal with isolated browser Print / Save PDF styling. See Build Step 3 for ledger rules and endpoints.

Admissions Fees structure opens a compact large modal with active session and class selection. The printable document uses a neutral school-name header, session dates, class, itemized rates/frequency/session totals and monthly tuition grid. Shared `fee-document-print` styling isolates either a receipt or a fee structure sheet from navigation and modal controls when printing.

## 1. Visual Direction
We use a **Modern Slate SaaS** design language (Tailwind CSS + `shadcn/ui` + `Lucide` icons + `Inter` font).
- **Clean, crisp, and alive—not flat or boring:** Subtle cool-gray canvas (`#F8FAFC`), pure white elevated cards (`#FFFFFF`), hairline borders (`#E2E8F0`), soft hover elevation (`shadow-sm` → `shadow-md`), and crisp semantic badges.
- **Neutral Canvas stays fixed; only School Brand Theme swaps:**
  - Fixed Slate Neutrals: canvas `#F8FAFC`, surface `#FFFFFF`, border `#E2E8F0`, text `#0F172A`, muted `#64748B`.
  - Dynamic Theme Variables (injected on `:root` by `ThemeProvider`):
    - `--color-primary` (buttons, links, active tabs)
    - `--color-accent` (highlights, progress bars, subtle pills)
    - `--color-sidebar-bg` (left navigation background)

## 2. Built-in School Theme Presets
Selected by **Root** during school creation (with live miniature snapshot preview) and overridable anytime by **Global Admin** in School Settings → Appearance.

School branding is loaded after authentication and on every fresh school login or browser refresh. Anonymous and Root sessions use the platform default; switching accounts clears the previous school's branding and ignores any stale in-flight response. The sidebar displays a logo area above the saved school name; the top header displays only the page title, and the browser title is `Page | School name`. Settings saves the name and selected preset together through `PATCH /school/settings` (`name`, optional `theme_preset`), applying the returned branding after a successful save. Unsaved theme selections remain local to the form. The existing `PATCH /school/theme` endpoint remains supported; both updates preserve unrelated `theme_config` metadata.

| Preset Key | Name | Primary | Accent | Sidebar BG |
| :--- | :--- | :--- | :--- | :--- |
| `ocean_blue` | Ocean Blue | `#2563EB` | `#0EA5E9` | `#0F172A` |
| `emerald` | Emerald Campus | `#059669` | `#10B981` | `#064E3B` |
| `royal_indigo` | Royal Indigo | `#4F46E5` | `#818CF8` | `#1E1B4B` |
| `sunset_amber` | Sunset Amber | `#D97706` | `#F59E0B` | `#292524` |
| `crimson_classic` | Crimson Classic | `#DC2626` | `#F87171` | `#1F2937` |
| `slate_dark` | Slate Dark | `#3B82F6` | `#38BDF8` | `#09090B` |

## 3. Strict Sizing & Anti-Bloat Rules
**DO NOT make buttons, modals, inputs, or typography too large.** Keep every screen balanced and compact like a modern SaaS dashboard.

- **Typography (`Inter`):**
  - Page Title (`H1`): `20px–22px` (`text-xl font-semibold tracking-tight`)
  - Section / Drawer Title (`H2`): `16px` (`text-base font-semibold`)
  - Card Title (`H3`): `14px` (`text-sm font-medium`)
  - Body & Table Cell: `13px–14px` (`text-sm font-normal`)
  - Labels / Table Headers: `12px` (`text-xs font-medium text-slate-500`)
- **Spacing & Radius:**
  - Page padding: `p-5` (desktop) / `p-4` (mobile).
  - Card padding: `p-4` (compact KPI) / `p-5` (standard).
  - Inputs & Buttons radius: `rounded-lg` (`8px`). Cards & Modals: `rounded-xl` (`12px`). Badges: `rounded-full`.
- **Buttons (`<Button />`):**
  - Default width is **`w-fit`** (`inline-flex items-center justify-center whitespace-nowrap`). Never stretch buttons randomly across wide screens.
  - `fullWidth` is allowed **only** on centered Auth cards (`/login`, `/root/login`, `/set-password`, `/verify-mfa`).
  - Fixed Heights:
    - `sm`: `h-8 px-3 text-xs` (table toolbar / row inline actions)
    - `md` *(default)*: `h-9 px-3.5 text-sm` (headers, forms, drawers)
    - `lg`: `h-10 px-4 text-sm` (auth submit only)
  - Variants: `primary`, `secondary`, `ghost`, `danger`. Footer order: `Cancel` (left), Primary (right).
- **Inputs & Password Field (`<Input />`, `<PasswordInput />`, `<Select />`):**
  - Height: `h-9` (standard forms), `h-10` (auth cards). Always `w-full` inside a bounded grid column (`max-w-[400px]` for auth, `grid-cols-1 md:grid-cols-2 gap-4` for forms).
  - **`<PasswordInput />`:** Every password field MUST include a right-side **eye / eye-off toggle button** (`Eye` / `EyeOff` from `lucide-react`) to show/hide the password.
- **Modals (`<Modal />` / `<ConfirmDialog />`):**
  - Compact max widths only:
    - `sm`: `max-w-[380px]` (confirmations, disable/delete school)
    - `md`: `max-w-[500px]` (small forms)
    - `lg`: `max-w-[680px]` (bulk preview / receipts)
  - Never render full-screen oversized modals for simple forms.
- **Detail Drawer (`<RecordDetailDrawer />`):**
  - Fixed `max-w-[460px] w-full` slide-over panel on row click. Sticky header, scrollable body, sticky footer with role-gated `Edit` button.
- **App Shell (`<AppShell />`):**
  - Left sidebar: `240px` fixed width using `var(--color-sidebar-bg)`.
  - Top header: `56px` (`h-14`) height with breadcrumb/page title on left, active session badge + user menu on right.

- **Feedback & Profile Settings:**
  - API and validation errors use a non-blocking toast in the top-right; do not render page-level red error banners for routine request failures.
  - Success confirmations also use toasts and disappear automatically.
  - Profile settings navigation uses a `240px` left rail with grouped labels, Lucide icons, and clear active/disabled states.

## 4. Page-to-Component Mapping Matrix

| Page / Screen | Layout Template | Shared Components |
| :--- | :--- | :--- |
| **School Login (`/login`)** | Centered Card (`max-w-[380px]`) | `<Input size="lg"/>`, `<PasswordInput size="lg"/>`, `<Button fullWidth size="lg"/>`, dev-only subtle link to `/root/login` |
| **Root Login (`/root/login`)** | Centered Card (`max-w-[380px]`) | `<Input size="lg"/>`, `<PasswordInput size="lg"/>`, `<Button fullWidth size="lg"/>` |
| **First Password / MFA** | Centered Card (`max-w-[380px]`) | `<PasswordInput size="lg"/>` / OTP input, `<Button fullWidth size="lg"/>` |
| **Root Dashboard** | `<AppShell/>` + `<PageHeader/>` | 4 compact `<KpiCard/>`s, `<DataTable/>` (recent schools) |
| **Root Schools & Create Wizard** | `<AppShell/>` + `<PageHeader/>` | `<DataTable/>`, `<RecordDetailDrawer/>`, `<ThemePickerWithPreview/>`, Bundle Selector Cards |
| **Root School Lifecycle (Disable / Delete)** | `<AppShell/>` + Stacked Cards (`max-w-2xl`) | `<Select/>`, `<Badge/>`, `<ConfirmDialog size="sm"/>` with typed confirmation, `<Button variant="danger" size="md"/>` |
| **Global Admin Dashboard** | `<AppShell/>` + `<PageHeader/>` | `<OnboardingChecklist/>` (Step 1: Session → Classes → Sections → Subjects), compact `<KpiCard/>`s |
| **School Settings & Appearance** | `<AppShell/>` + Tabbed Card (`max-w-3xl`) | `<Input/>`, `<ThemePickerWithPreview/>`, sticky Save bar |
| **Sessions / Classes / Sections / Subjects** | `<AppShell/>` + `<PageHeader/>` | `<DataTable/>` (row-click), `<RecordDetailDrawer/>`, compact `<Modal size="md"/>` |
| **Admissions** | `<AppShell/>` + `<PageHeader/>` | Filter toolbar, `<DataTable/>` (row-click), `<RecordDetailDrawer/>`, `<Modal size="md"/>` |
| **Attendance *(Step 2)*** | `<AppShell/>` + `<PageHeader/>` | Filter bar (Session, Class, Section, Date), `<DataTable/>` with status toggle pills (`Present`/`Absent`/`Leave`) |
| **Fees & Receipts *(Step 2)*** | `<AppShell/>` + `<PageHeader/>` | `<KpiCard/>`s (Collected, Due), `<DataTable/>`, `<RecordDetailDrawer/>`, printable Receipt `<Modal size="lg"/>` |
| **Certificates *(Step 2)*** | `<AppShell/>` + `<PageHeader/>` | Template picker cards, Student selector, printable PDF Preview `<Modal size="lg"/>` |

### Compact badges

Use the shared `<Badge/>` / `<StatusBadge/>` for status labels in tables, profile pages and record modals. All badges use 20px height, 10px text, 8px horizontal padding and a fully rounded shape. Use emerald for success, amber for pending/partial, rose for errors and slate for inactive/neutral. Staff roles are selected at creation and displayed read-only when editing.

### Login background

Root and school login share `frontend/image.png`, imported as `loginBackground` in `frontend/src/modules/auth/LoginPages.tsx`. Vite bundles the imported image. To replace it with PNG, JPG/JPEG, WebP, AVIF or SVG, add the file under `frontend/` and update the import with the exact filename and extension. The background uses centered `cover` sizing and a 35% dark Slate gradient overlay; the white login form stays fully opaque. Adjust both gradient alpha values together to change the overlay strength.

### Calendar, attendance register and staff details

Attendance uses a horizontally scrollable month-to-date register with sticky student names, descending date columns, P/A/L/H semantic badges and a legend. Sundays and school holidays are gray; ordinary event columns are blue and remain markable. The selected date is the first column, followed by earlier dates down to the first of that month. The active session appears in the shared header from school branding. Fee structures are class cards containing component tables, applicable to every section; read-only roles retain view/print access. Quick links use elevated colored cards. See the latest staff access refinements in ROLES_AND_JOURNEY.md for student tabs and Aadhaar visibility.

### Administrator tools and attendance refinements

Group sidebar links under Overview, Academic Setup, People & Admissions, Daily Operations, Finance and System, in the exact order defined above. Session-management links appear only for Global Admin/Academic Controller. Use the school primary color for the compact header session badge. Sections and subject codes use the shared compact Badge. Fee structures use separate full-width class tables, each applying to all sections. Fee Collector quick actions form an aligned icon-card grid. Collect Fees uses the same card colors, spacing, icon size and hover styling as the other shortcuts.

Student profiles include a monthly Attendance tab with recorded-day widgets, a donut graph and day badges. The main register switches Students/Teachers; both require a centered save confirmation. Dashboard attendance charts expose Students/Teachers tabs. Authorized teacher Aadhaar reveal controls match the student show/hide pattern and never appear for masked read-only roles.

Audit Logs is a compact read-only table with Time, Actor, Role badge, Module, semantic Action badge, and `truncate max-w-[380px]` Details with a plain tooltip. Root also sees School. Filter panel: dates, module, action, role and Root school code; actor/summary search stays inline. Never render raw payloads or UUIDs in the table. Row clicks open a centered read-only modal with focused Old value (rose) and New value (emerald) sections. The details endpoint returns only allowlisted changed business fields and human-readable related names; passwords, MFA secrets, Aadhaar, request bodies and profile JSON never enter snapshots. Older entries without snapshots display their summary with an unavailable-details note.

Global Admin alone sees Data Explorer. Use a table selector, debounced global/table search, counts across tables, server pagination and a horizontally scrollable DataTable. `paginationEnabled=false` delegates paging to the API; existing tables retain local pagination. Row details open a centered compact modal with registry-defined text/date/number/enum controls and confirmation on Save. Immutable/system fields and unsafe operational edits stay read-only. See [administrator tools and attendance](../phases/phase-1/ADMIN_TOOLS_AND_TEACHER_ATTENDANCE.md) for access, APIs and validation.

Shared calendar: all six school-role dashboards use the same EventCalendar with month navigation, date selection and upcoming school events/holidays. Staff dashboards place it below role-specific widgets and shortcuts. Global Admin/Viewer retain setup-progress gating. Calendar reads come from the existing school-scoped dashboard response, without an extra request or expanded edit permissions.

Fee structure tables show Component, Type badge, Amount and State (plus authorized actions). Session and Class appear only in the table header; All sessions renders a separate table per session/class pair. Page Print previews the selected session with a class selector; each class-header Print opens that exact session/class fee sheet. Print remains available to permitted read-only roles and uses the isolated school-branded fee document.

### Table controls and detail layouts (30 December 2026)

- Use `Dropdown` for every application dropdown, including forms and pagination. It renders a button/combobox with a portal-mounted div listbox; option elements in JSX are configuration only. Support keyboard navigation, selection, Escape, outside-click dismissal, disabled options and required form validation. Never introduce native select popups.
- Search uses the same relaxed `h-10`, fixed 240px desktop width (`sm:w-[240px] sm:flex-none`) beside common filters, with full available width below `sm`. Filter controls use `h-10` and minimum 180px, wrap naturally, and keep their labels visible. Extra filters live in the **More filters** right panel. Inline filters apply immediately. Editing secondary filters in More filters changes drafts only: **Apply filter** commits them; closing the panel discards them. Clear inside the panel is also staged.
- Sort by clicking sortable column headings; toggle ascending/descending with a visible arrow and `aria-sort`. Do not put sorting controls in filter panels. Filter/sort the full dataset before local pagination; server-paginated audit sorting happens in the API.
- Sessions: inline Session and Status, initially ACTIVE. Classes: inline Class and Section, no teacher filter. Subjects: search only, no filters. Timetable: inline Class and Section. Admissions: inline Class and Status, initially PENDING. Students and Teachers: inline Class and Section; remaining filters in the right panel. Attendance: Students/Teachers selector on the right of the page heading; inline Class, Section and month-only picker; session/status in the right panel. Teacher attendance uses month and search. Events: Active & upcoming / Expired tabs with a month-only filter beside search. Fees: inline Class, Section and Balance; session in the right panel.
- Reuse `ClassBadge` for class/section values and `StatusBadge` for semantic statuses. All badges retain the shared 20px height and 10px label. Fee Register highlights the current calendar month in emerald without losing the paid/partial/due text semantics.
- Classes table: Class / Section badge, Subject count, Class teacher, Monitor, Students and role-gated Actions. Its wide detail modal preserves class information and presents Subject, Teacher, Sun through Sat columns, with period badges. This detail table has no toolbar or pagination.
- Subjects table: Subject name, Code badge, Teacher count, role-gated Actions. Detail modal: code/count information, then Teacher ID, Name and assigned class badges. Teacher IDs are public employee codes. No modal search/filter/pagination.
- Promotion supports individual row selection and Select all across the filtered roster, retaining selections across pagination. Counts, review and atomic submission include selected students only; deselected students remain unchanged.
- Dashboard attendance Students/Teachers tabs sit on the right of the card heading, aligned like fee Monthly/Annual tabs.
- Skeletons change with these layouts: match relaxed filter rows, class/subject column counts, timetable's three KPIs, and modal-specific class/subject/audit sections. Keep the shell mounted.

Academic overview APIs: `GET /school/setup/classes/overview` returns separate class/section rows with active-session student count, monitor and class-teacher labels. `GET /school/setup/subjects/{id}/details` returns code, associated teacher count and public teacher/class labels. Both enforce school/module permissions. Audit details: `GET /audit-logs/{id}`, ROOT across schools and GLOBAL_ADMIN restricted to its school; list API accepts allowlisted `sort_by` and `sort_direction`.

Use the shared `SearchField` primitive for list/register search. It must not grow with toolbar free space; its loading placeholder uses the same responsive width. Data Explorer forwards header sorting to the paginated API using allowlisted visible columns; related fields sort by school-scoped display names. Teacher attendance includes class/section filters based on class-teacher assignments. Audit snapshots may include allowlisted profile and theme fields individually, never their complete JSON objects; attendance entries compare compact old/new status counts.


### Current UI refinements

- Common inline filters apply immediately, with no Apply button. Only the More filters side panel uses Apply and discards canceled changes. Session, class/section, month, event month and fee balance controls follow this rule. Timetable has no search. Teacher tables omit the class/section assignment column; eligible class badges remain.
- Dropdowns share one bordered, keyboard-accessible div-based control. Promotion's inline choices align with labels. Records-per-page controls are 80px wide and 36px high; popup edges align with the complete control, including padding, and flip upward when needed.
- Monthly/Annual chart switches use the active school primary theme color. Fee structure header actions stay on the right; top session/class filters display only the chosen class. Individual structure tables have no toolbar, search, filter or pagination.
- Detail modals omit Edit/Delete controls. Use row actions for edits/deletions and confirmation on save/delete. All modals use a reference-counted body/html scroll lock, including nested confirmation/print modals.
- Class details add subject-code pills before assigned teacher/period tables; table rows include subject count. Academic setup stores class/session subject assignments separately from timetable-derived teachers.
- Admissions shows five status widgets (All, Pending, Approved, Final enrolled, Rejected). One compact initial form, one-click decision, and one compact placement-only final modal replace the previous four-stage flow.
- Documents & Certificates uses a dedicated six-column history table (four in profiles), immediate type/recipient filters and secondary session filter. Compact profile summaries show the latest three issued documents. Match these layouts with certificate-specific skeletons.
- Bonafide/student and bonafide/service teacher print sheets follow the provided double-border landscape template: school heading and address/affiliation/code, reference/date, themed underlined title, recipient statement, purpose callout, preparer/signatory lines and school seal. Frozen school theme color is used, not the current theme. ID and report documents use portrait print layouts. Print styles isolate only the saved document and release overflow constraints for printing.


Student Documents refinement: keep three compact action cards at the top. Each Generate action opens a tailored md modal rather than a generic type selector. Card visibility follows the explicit ID/Bonafide versus Report generation permissions. History columns are document number, type, session, Details / Purpose, Issued by, issued date and Actions. Use readable View / Print links; they are read actions and remain available to Viewer. Compact profile summaries retain four columns and the latest three records. Full central history includes recipient name/code and uses nine columns. Skeletons mirror the three cards and seven-column student history. Print actions open the frozen preview and request browser printing after the saved HTML has mounted; View never prints automatically.


### CR80 documents and current control refinements

- ID cards are live HTML/CSS, never static image backgrounds: 85.6 x 54 mm or portrait 54 x 85.6 mm. Freeze the school's primary/accent values in the document and expose them locally as --color-primary/--color-accent. Include the school logo/name, session, photo placeholder, student name, placement, roll, admission number and guardian phone. QR is optional. Bulk A4 sheets use explicit 10/9-card pages with dashed cut lines and 100% print scale.
- Document tables use icon-only Eye/Printer actions with accessible names and hover titles. Session is an immediate inline filter; Details/Purpose must provide an explicit searchable/sortable value. Match three inline controls in the central history skeleton, two in student history, and retain the compact summary layout.
- Report identity is a labeled two-column definition list, subject results show Maximum/Obtained/Grade, and percentage occupies a new highlighted line. Do not print remarks. All filled certificate values are bold. School logos are colored in headers and grayscale/low-opacity as watermarks when present.
- Timetable section filters contain unique section names and apply across classes. Teacher attendance has Month and Search only, with its own one-control skeleton. Attendance Save stays disabled until there is a change and returns to disabled after successful saving. Student and teacher Aadhaar share grouped bullet masking.
- Plain Add/Add row buttons use the shared Plus icon automatically; preserve existing explicit icons without duplication. Settings skeletons reflect the expanded school profile/contact form and logo area.


### Document clearance, receipts and school login cover

- Document titles use a clear sans-serif school-name stack (Trebuchet MS, Segoe UI, Arial). Certificate logo watermarks occupy 58% at 11% opacity; ID card watermarks occupy 46% at 10%. Keep the colored header logo. No saved logo means no watermark. Bulk A4 sheets use a 1.5 mm gap between true-size CR80 cards and retain 10/9 cards per sheet.
- Student/Teacher Documents exposes a role-gated Issue document button. No Dues is an administrator clearance document; payment receipts are auto-generated, with received/discount/settled line columns when a discount exists. Keep financial totals private to existing fee readers. Match the new document issue header in student skeletons.
- Collect Fees asks for gross fees to settle, optional discount and mandatory reason for positive discounts. Show gross, discount and actual cash distinctly. Use amber for discounts, emerald for money received; never label waived fees as cash collection. History includes Discount separately; register rows show it under Collected.
- Settings supports an embedded school login cover (PNG/JPEG/WebP, 2 MB, 4096 px maximum); update its skeleton with a cover section. Confirm Remove logo/Remove cover in a compact modal before altering the draft; Save persists changes. Existing document snapshots stay unchanged.
- `/login` requests only public primary/accent colors and cover after school-code entry, using a cancellable debounce. Without a cover, show a low-opacity gradient in that school's theme. Keep the form opaque and readable. Root login and development-only credential rules retain their existing behavior. Never expose Settings metadata, contacts, credentials or flags through public branding.


### Pending fees, receipt chooser and remembered login styling

- No Dues with outstanding fees opens a nested Pending fees modal, not an error toast. Show Previous session dues and Total pending summary cards, then unpaid months/components grouped by session with tabular currency and session subtotals. Omit fully settled lines. Closing this modal returns to the existing issue form.
- Issue document -> Fee receipt uses a wider modal and a four-column saved-receipt table with search, pagination and icon-only View/Print. Default to All sessions; do not expose a new issue/submit action for receipts. Use SavedReceiptsSkeleton while fetching; abort stale receipt requests when recipient/session changes.
- Remembered login appearance uses `campusos_login_school` (a public school-code cookie, SameSite=Lax, Secure on HTTPS, one-year lifetime) plus `campusos_login_appearance_v1` in localStorage for validated theme colors/cover only. Images are too large for cookies. Initialize the login background synchronously from a matching cache, then refresh public branding; unknown partial codes do not replace the remembered image. Empty fields keep the remembered school appearance. Missing/disabled remembered schools clear it; unavailable storage falls back to a network lookup.
- Authenticated branding loads and saved school-setting changes refresh the public image cache. Never cache credentials, tokens, personal records or financial data. The remembered code styles the page only: School ID, email/password and MFA behavior retain existing environment rules. Root login retains its own styling.
- Uploaded assets remain Base64 image data in PostgreSQL `schools.theme_config`: `logo_data` and `login_cover_data`. Issued documents freeze their own logo copy. Public login branding returns only school_code, primary/accent colors and login cover; no private school metadata.


### Dropdown first-paint positioning

The shared div-based Dropdown measures its anchor in useLayoutEffect and keeps the portal hidden until its position is ready. Clear stored coordinates on close so reopening cannot reveal stale placement. No visible frame may show a menu at the viewport origin. Keyboard navigation adjusts only the listbox scrollTop; avoid scrollIntoView, which can scroll modal/page ancestors. Preserve viewport clamping, upward opening, outside-click dismissal and keyboard behavior. Dropdown changes do not add a loading skeleton because positioning finishes before paint.


### Operational forms and role dashboards

- Dashboard shortcut cards fill a single full-width responsive row; Academic shortcuts must not be squeezed into one half-width card. New-school admin profile update appears immediately above setup progress. Academic setup progress covers session, classes/sections and subjects. Remove synthetic session-end calendar entries.
- Shared sidebar branding uses the uploaded logo for all roles. Place school name, board type, then affiliation below the logo. Settings has separate School details, Theme & appearance and Users tabs.
- Admission and teacher forms use grouped information sections and repeatable education/experience rows. All collected values, including blood group and both parent identities, must appear in the saved profile overview; preserve Aadhaar masking permissions.
- Class add rows have individual class subject checkboxes and Select all/Clear all. Teaching eligibility labels include section (`5 A`, `5 B`); a class-only selection must not silently grant every new section. Class detail values offer compact pencil shortcuts for class teacher and monitor.
- Fee component create modal uses common session/class selectors followed by repeated Type / Component / Amount rows, Remove and + Add row. Save all rows atomically. Edit still confirms at save time.
- Student and teacher attendance correction confirmation adds a required reason textarea only for existing marks that change. Disable Confirm until a valid reason is entered. Keep Save disabled until records change.
- Document recipients use searchable div dropdowns with both name and human-readable ID. Bulk ID generation offers Students/Teachers and explicit class/section checkbox multi-selects, Select all/Clear all, orientation and optional identity QR. Continue using true-size CR80 HTML/CSS cards, cut lines and gaps on A4 sheets. Every generated card enters frozen document history.
- Update dashboard, settings, class and document skeletons with the corresponding layout. Keep AppShell visible throughout loading; skeletons remain within content/modals.


## Responsive forms, assessment entry and private attachments

- Every required control uses `FieldLabel` and native `required` (or `aria-required`). Render one rose `*`, preserve the accessible field name, and leave optional/disabled fields unmarked. Mother Aadhaar is optional. Keep explicit existing stars single.
- Keep the 56px shared header visible. Show the role beside the page name; omit the role beneath the profile name. Use the persistent sidebar from `lg`; below it use a focus-trapped drawer, dismissible by backdrop/Escape, with background scrolling frozen.
- Page actions wrap; filters and pagination stack on narrow screens. Tabs scroll horizontally within their container. Inputs, labels and fieldsets must shrink within their cards. Registers/tables have their own horizontal scrolling; the page itself must not overflow.
- Modal panels use dynamic viewport height, internal vertical scrolling and responsive padding. Forms default to one column, expand at `sm`, and preserve print-only physical dimensions. File inputs must fit their container. Coarse-pointer controls use readable 16px inputs and at least 44px height.
- Assessment entry places Assessment at the top, followed by the class's full subject list. Each row has Maximum, Obtained and optional Remarks (presets plus Other). Mobile uses labeled subject cards; desktop aligns columns. Saving an existing assessment asks for confirmation. Its skeleton mirrors the assessment selector and subject rows.
- Fee component modal places common Session/Class side by side from `sm`, then repeatable component rows. Teacher creation includes a searchable teaching-subject picker.
- Student/Teacher Documents includes a separate private Uploaded documents section for Global Admin, Office and Academic. Upload uses a compact titled/category/file modal; removal uses the shared confirmation. Loading uses a documents-table skeleton; failure stays inside that section. Generated certificate history remains separate.
- Update page-specific skeletons whenever page geometry changes. Verify the production build at 320, 375, 768, 1024 and 1440px, including role dashboards, detail tabs, navigation drawers and open modals. Run `npm --prefix frontend run test:responsive` after building (Chromium required; `BROWSER_BIN` can select the browser).


### Required stars and profile document actions

- `FieldLabel` renders both existing literal asterisks and inferred required markers in `text-rose-600`; no black required stars. Standalone field-group/header stars use the same color.
- Add Class/Subject modals show a Remove row action on each draft row. Keep at least one row; removing an unsaved row never calls a delete API.
- Student/Teacher Documents has one top action row: Issue document, Upload document (each role-gated). Upload history precedes Issued documents; both retain independent table skeletons. Upload accepts PDF/PNG/JPEG/WebP up to 2 MB, enforced in frontend and backend.
- Timetable cell editing shows the saved teacher/subject before subject selection, including the first period. Preserve the current teacher in the options table even when no longer eligible, show the reason, and disable invalid assignment/swap actions. First-period class-teacher rules remain enforced on writes.

- Private upload history uses the `uploads` table skeleton (no generated-document action cards). Timetable teacher choices use `teacher-options`, a four-column table skeleton with no search, filters or pagination.

`ProfileDocuments` composes the shared history panel and private uploads for both recipient types. `CertificatesPanel.headerActions` adds the top upload action; `beforeHistory` places recipient action cards and private-upload history above the issued table. `UploadedDocuments` supports controlled `open`/`onOpenChange` and `hideUploadButton` so the profile has a single action row.


## Data Migration

Place Data Migration in Global Admin's System navigation before Data Explorer. Use Slate white/bordered cards on the fixed canvas with local primary `#0F766E` and accent `#14B8A6`. Keep the shared shell/header and role presentation unchanged.

Use a compact responsive five-step strip, target-session/download bar, workbook/per-entity upload modes, horizontal entity tabs, bounded file-drop zone, removable file rows, validation counts table and paginated row-error table. Required controls use red markers. Valid counts use emerald, errors rose, skipped-row confirmation amber. Common div Dropdown, DataTable, badges, Modal and compact buttons are reused; no native select popups.

`MigrationSkeleton` matches the initial heading, step strip, session/download card and upload card. `MigrationValidationSkeleton` mirrors the preview header, four-column/four-row counts table and import footer. Completion replaces the workflow with aggregate cards, opening total and four quick links. Controls wrap on mobile/tablet, tabs and tables scroll within their containers, and import confirmation freezes the background.

See [Data Migration](../phases/phase-1/DATA_MIGRATION.md) for API and field mappings. Fee collection adds a separate opening-balance amount area when an imported enrollment has opening debt; fee history includes opening amounts and its own outstanding total.
