import { FieldLabel } from './FieldLabel'
import { Dropdown } from './Dropdown'
import { ChevronFirst, ChevronLast, ChevronLeft, ChevronRight } from 'lucide-react'
import { Button } from './Button'
import { PAGE_SIZES, type PaginationControls } from './usePagination'

export function Pagination({ pagination, disabled = false }: { pagination: PaginationControls; disabled?: boolean }) {
  const { page, pageCount, pageSize, total, start, end, setPage, setPageSize } = pagination
  return <nav aria-label="Record pagination" className="flex flex-col items-start justify-between gap-3 sm:flex-row sm:flex-wrap sm:items-center rounded-b-xl border-t border-slate-200 bg-white px-3 py-3">
    <div className="flex flex-wrap items-center gap-4">
      <FieldLabel className="flex items-center gap-2 text-xs text-slate-500">Records per page
        <Dropdown value={pageSize} disabled={disabled} onChange={(event) => setPageSize(Number(event.target.value))} className="h-9 w-[80px] shrink-0 rounded-lg border border-slate-300 bg-white px-2 text-xs text-slate-700 disabled:opacity-50">
          {PAGE_SIZES.map((size) => <option key={size} value={size}>{size}</option>)}
        </Dropdown>
      </FieldLabel>
      <span aria-live="polite" className="text-xs tabular-nums text-slate-500">{start}–{end} of {total} records</span>
    </div>
    <div className="flex max-w-full items-center gap-1 self-end">
      <Button type="button" size="sm" variant="ghost" aria-label="First page" disabled={disabled || page === 1} onClick={() => setPage(1)}><ChevronFirst size={15} /></Button>
      <Button type="button" size="sm" variant="secondary" aria-label="Previous page" disabled={disabled || page === 1} onClick={() => setPage(page - 1)}><ChevronLeft size={15} /></Button>
      <span className="px-2 text-xs tabular-nums text-slate-600">Page {page} of {pageCount}</span>
      <Button type="button" size="sm" variant="secondary" aria-label="Next page" disabled={disabled || page === pageCount} onClick={() => setPage(page + 1)}><ChevronRight size={15} /></Button>
      <Button type="button" size="sm" variant="ghost" aria-label="Last page" disabled={disabled || page === pageCount} onClick={() => setPage(pageCount)}><ChevronLast size={15} /></Button>
    </div>
  </nav>
}
