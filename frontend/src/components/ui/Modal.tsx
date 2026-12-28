import { X } from 'lucide-react'
import type { ReactNode } from 'react'
export function Modal({ open, title, children, onClose, size = 'md' }: { open: boolean; title: string; children: ReactNode; onClose: () => void; size?: 'sm' | 'md' | 'lg' | 'xl' }) {
  if (!open) return null
  const widths = { sm: 'max-w-[380px]', md: 'max-w-[500px]', lg: 'max-w-[780px]', xl: 'max-w-[1000px]' }
  return <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4" role="dialog" aria-modal="true"><div className={`w-full ${widths[size]} max-h-[90vh] overflow-y-auto rounded-xl bg-white shadow-xl`}><div className="sticky top-0 flex h-12 items-center justify-between border-b bg-white px-5"><h2 className="text-base font-semibold">{title}</h2><button onClick={onClose} className="rounded p-1 text-slate-500 hover:bg-slate-100"><X size={18} /></button></div><div className="p-5">{children}</div></div></div>
}
