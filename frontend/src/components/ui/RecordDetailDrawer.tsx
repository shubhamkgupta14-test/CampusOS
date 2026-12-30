import { DrawerSkeleton } from './PageSkeletons'
import { useState, type ReactNode } from 'react'
import { Button } from './Button'
import { Modal } from './Modal'
export function RecordDetailDrawer({ open, title, children, onClose, onEdit, onDelete, loading = false }: { open: boolean; title: string; children: ReactNode; onClose: () => void; onEdit?: () => void; onDelete?: () => void; loading?: boolean }) {
  const [action, setAction] = useState<'edit' | 'delete' | null>(null)
  return <><Modal size="lg" open={open} title={title} onClose={onClose}><div>{loading ? <DrawerSkeleton /> : children}</div>{!loading && (onEdit || onDelete) && <div className="mt-5 flex justify-end gap-2">{onDelete && <Button variant="danger" onClick={() => setAction('delete')}>Delete</Button>}{onEdit && <Button onClick={onEdit}>Edit</Button>}</div>}</Modal><Modal open={open && !!action} title={action === 'delete' ? 'Confirm deletion' : 'Confirm edit'} size="sm" onClose={() => setAction(null)}><p className="text-sm">{action === 'delete' ? 'Permanently delete this record?' : 'Open this record for editing?'}</p><div className="mt-4 flex justify-end gap-2"><Button variant="secondary" onClick={() => setAction(null)}>Cancel</Button><Button onClick={() => { (action === 'delete' ? onDelete : onEdit)?.(); setAction(null) }}>Confirm</Button></div></Modal></>
}
