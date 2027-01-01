import type { ReactNode } from 'react'
export function PageHeader({ title, description, action }: { title: string; description?: string; action?: ReactNode }) {
  return <div className="mb-5 flex flex-wrap items-start justify-between gap-3"><div className="min-w-[220px] flex-1"><h1 className="text-xl font-semibold tracking-tight text-slate-900">{title}</h1>{description && <p className="mt-1 text-sm text-slate-500">{description}</p>}</div>{action&&<div className="ml-auto flex shrink-0 justify-end">{action}</div>}</div>
}
