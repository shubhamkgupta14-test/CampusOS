import { Pencil, Trash2, X } from 'lucide-react'
import type { ReactNode } from 'react'
import { Button } from './Button'
export function RecordDetailDrawer({ open, title, children, onClose, onEdit, onDelete }: { open: boolean; title: string; children: ReactNode; onClose: () => void; onEdit?: () => void; onDelete?: () => void }) {
  if (!open) return null
  return <div className="fixed inset-0 z-40 bg-slate-950/30" onMouseDown={onClose}><aside onMouseDown={(event) => event.stopPropagation()} className="ml-auto flex h-full w-full max-w-[460px] flex-col bg-white shadow-xl"><header className="flex h-14 items-center justify-between border-b px-5"><h2 className="text-base font-semibold">{title}</h2><button onClick={onClose} className="rounded p-1 text-slate-500 hover:bg-slate-100"><X size={18} /></button></header><div className="flex-1 overflow-y-auto p-5">{children}</div>{(onEdit || onDelete) && <footer className="flex justify-end gap-2 border-t bg-white p-4">{onDelete && <Button variant="danger" onClick={onDelete} aria-label="Delete record"><Trash2 size={16} /></Button>}{onEdit && <Button onClick={onEdit} aria-label="Edit record"><Pencil size={16} /></Button>}</footer>}</aside></div>
}
