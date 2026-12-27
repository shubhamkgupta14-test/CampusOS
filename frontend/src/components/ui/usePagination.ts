import { useState } from 'react'

export const PAGE_SIZES = [10, 25, 50, 100] as const
export type PaginationControls = {
  page: number; pageCount: number; pageSize: number; total: number; start: number; end: number
  setPage: (page: number) => void; setPageSize: (size: number) => void
}

/** Paginate only after the caller has filtered and sorted the complete dataset. */
export function usePagination<T>(rows: T[], resetKey = '') {
  const [state, setState] = useState({ page: 1, pageSize: 10, resetKey })
  const total = rows.length
  const pageCount = Math.max(1, Math.ceil(total / state.pageSize))
  const page = state.resetKey === resetKey ? Math.min(state.page, pageCount) : 1
  // Synchronize changed filters and shrinking datasets before rendering any rows.
  if (state.resetKey !== resetKey || state.page !== page) setState({ ...state, page, resetKey })
  const start = total ? (page - 1) * state.pageSize + 1 : 0
  const end = Math.min(page * state.pageSize, total)
  const setPage = (value: number) => setState((previous) => ({ ...previous, resetKey, page: Math.max(1, Math.min(value, pageCount)) }))
  const setPageSize = (value: number) => {
    if (PAGE_SIZES.some((size) => size === value)) setState({ page: 1, pageSize: value, resetKey })
  }
  return { pageRows: rows.slice((page - 1) * state.pageSize, end), page, pageCount, pageSize: state.pageSize, total, start, end, setPage, setPageSize }
}
