# Frontend Agent Rules (`frontend/`)

- Framework: React + Vite + TypeScript + Tailwind CSS + `shadcn/ui` + Lucide Icons (`Inter` font).
- Structure: Place each feature inside `src/modules/<module_name>/` and reusable UI primitives in `src/components/ui/`.
- Keep all dependencies in `frontend/package.json` (never in repo root).
- Keep only public `VITE_*` variables in `frontend/.env` (never put secrets or DB creds here).
- Every data-dependent page/section must have a page-specific skeleton composition. When adding or changing UI layout, update its skeleton (columns, KPI count, control sizes, responsive grid and section order) in the same change. Keep AppShell mounted; skeletons replace main content or the loading region inside a modal, never the sidebar/header. Follow the Skeleton Loading System rules in the design document.
- Never hardcode API URLs or ports—always read `import.meta.env.VITE_API_BASE_URL`.
- Strictly follow `../docs/design-and-theme/DESIGN_SYSTEM.md`:
  - Modern Slate SaaS look (fixed `#F8FAFC` canvas, `#FFFFFF` cards, `#E2E8F0` borders; swap only `--color-primary`, `--color-accent`, `--color-sidebar-bg`).
  - Compact sizing: no oversized buttons (`h-9` default, `w-fit`), modals (`max-w-[380px]/[500px]/[680px]`), or giant headings.
  - Always use `<PasswordInput />` with an eye/eye-off toggle for every password field.
  - Every table row click opens `<RecordDetailDrawer />` with row actions outside the read-only detail modal.
  - Show the `"Root Console →"` link on `/login` **only** when `VITE_APP_ENV === 'development'` and `VITE_SHOW_ROOT_LOGIN_LINK === 'true'`.

- Use the shared div-based `<Dropdown />` everywhere; no native select popups. Keep common filters inline and apply immediately; only secondary filters in `<FilterPanel />` use Apply to commit drafts. Sort with table headers, never filter-panel sort dropdowns. Preserve page-specific skeleton layouts in the same change.
