import type { ReactNode } from 'react'
export function Badge({ children, tone = 'neutral' }: { children: ReactNode; tone?: 'neutral' | 'success' | 'danger' }) {
  const colors = { neutral: 'bg-slate-100 text-slate-600', success: 'bg-emerald-50 text-emerald-700', danger: 'bg-red-50 text-red-700' }
  return <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${colors[tone]}`}>{children}</span>
}
