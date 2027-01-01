import type { ReactNode } from 'react'
export function Badge({ children, tone = 'neutral' }: { children: ReactNode; tone?: 'neutral' | 'success' | 'danger' | 'warning' | 'info' | 'brand' }) {
  const colors = { brand: 'bg-[var(--color-primary)] text-white', neutral: 'bg-slate-100 text-slate-600', success: 'bg-emerald-50 text-emerald-700', danger: 'bg-rose-50 text-rose-700', warning: 'bg-amber-50 text-amber-700', info: 'bg-blue-50 text-blue-700' }
  return <span className={`inline-flex h-5 shrink-0 items-center justify-center whitespace-nowrap rounded-full px-2 align-middle text-[10px] font-medium leading-none ${colors[tone]}`}>{children}</span>
}

export function StatusBadge({ children }: { children: string }) {
  const status = children.toUpperCase().replaceAll(' ', '_')
  const tone = ['ACTIVE', 'PRESENT', 'APPROVED', 'ENROLLED', 'FINAL_ENROLLED', 'PAID', 'AVAILABLE'].includes(status) ? 'success'
    : ['INACTIVE', 'DISABLED', 'REJECTED', 'ABSENT', 'EXPIRED'].includes(status) ? 'danger'
    : ['ENQUIRY', 'APPLIED', 'PENDING', 'PARTIAL', 'LATE', 'HALFDAY', 'HALF-DAY', 'DETAINED', 'DETAIN', 'SKIP', 'SKIPPED'].includes(status) ? 'warning'
    : ['PROMOTED', 'PASS_OUT', 'PASSED_OUT', 'PASSOUT'].includes(status) ? 'info' : 'neutral'
  return <Badge tone={tone}>{children}</Badge>
}

export function ClassBadge({children}:{children:ReactNode}) { return <Badge tone="brand">{children}</Badge> }
