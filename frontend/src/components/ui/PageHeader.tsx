import type { ReactNode } from 'react'
export function PageHeader({ title, description, action }: { title: string; description?: string; action?: ReactNode }) {
  return <div className="mb-5 flex min-w-0 flex-col items-start sm:flex-row sm:flex-wrap justify-between gap-3"><div className="min-w-0 flex-1"><h1 className="break-words text-lg font-semibold sm:text-xl tracking-tight text-slate-900">{title}</h1>{description && <p className="mt-1 text-sm text-slate-500">{description}</p>}</div>{action&&<div data-page-actions className="flex w-full min-w-0 flex-wrap justify-start sm:ml-auto sm:w-auto sm:shrink-0 sm:justify-end">{action}</div>}</div>
}
