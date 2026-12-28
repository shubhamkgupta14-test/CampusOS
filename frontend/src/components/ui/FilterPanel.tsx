import { useEffect, useId, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { SlidersHorizontal, X } from 'lucide-react'
import { Button } from './Button'

export function FilterPanel({ children, active = 0, onClear }: { children: ReactNode; active?: number; onClear?: () => void }) {
  const [open, setOpen] = useState(false)
  const titleId = useId()
  useEffect(() => {
    if (!open) return
    const previous = document.activeElement as HTMLElement | null
    const overflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const keyboard = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
      if (event.key !== 'Tab') return
      const items = [...document.querySelectorAll<HTMLElement>(`[data-filter-panel="${titleId}"] button, [data-filter-panel="${titleId}"] input, [data-filter-panel="${titleId}"] select`)].filter((item) => !item.hasAttribute('disabled'))
      const first = items[0], last = items.at(-1)
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
    }
    document.addEventListener('keydown', keyboard)
    document.querySelector<HTMLElement>(`[data-filter-panel="${titleId}"] button`)?.focus()
    return () => { document.body.style.overflow = overflow; document.removeEventListener('keydown', keyboard); previous?.focus() }
  }, [open, titleId])
  return <><Button type="button" variant="secondary" aria-label="Filter and sort" title="Filter and sort" onClick={() => setOpen(true)}><SlidersHorizontal size={16} />{active > 0 && <span className="ml-1.5 rounded-full bg-indigo-100 px-1.5 text-[10px] text-indigo-700">{active}</span>}</Button>{open && createPortal(<div className="fixed inset-0 z-[80] bg-slate-950/35" onMouseDown={(event) => { if (event.target === event.currentTarget) setOpen(false) }}><aside role="dialog" aria-modal="true" aria-labelledby={titleId} data-filter-panel={titleId} className="absolute inset-y-0 right-0 flex w-full max-w-[380px] flex-col bg-white shadow-2xl"><header className="flex items-center justify-between border-b p-5"><h2 id={titleId} className="text-base font-semibold">Filters & sort</h2><button type="button" aria-label="Close filters" onClick={() => setOpen(false)} className="rounded-lg p-2 hover:bg-slate-100"><X size={18} /></button></header><div className="flex-1 space-y-5 overflow-y-auto p-5">{children}</div><footer className="flex justify-between border-t p-4">{onClear && <Button variant="ghost" onClick={onClear}>Clear filters</Button>}<Button onClick={() => setOpen(false)}>Show results</Button></footer></aside></div>, document.body)}</>
}

export function MultiFilter({ label, value, options, onChange }: { label: string; value: string[]; options: { id: string; name: string }[]; onChange: (value: string[]) => void }) {
  return <fieldset><legend className="mb-2 text-xs font-semibold text-slate-600">{label}</legend><div className="max-h-48 space-y-1 overflow-y-auto rounded-lg border p-2">{options.map((option) => <label key={option.id} className="flex cursor-pointer items-center gap-2 rounded px-2 py-1.5 text-sm text-slate-700 hover:bg-slate-50"><input type="checkbox" checked={value.includes(option.id)} onChange={(event) => onChange(event.target.checked ? [...value, option.id] : value.filter((item) => item !== option.id))} />{option.name}</label>)}{!options.length && <p className="p-2 text-xs text-slate-400">No options available.</p>}</div></fieldset>
}
