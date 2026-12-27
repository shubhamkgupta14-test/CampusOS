import { useRef, useState, type FormEvent, type ComponentProps } from 'react'
import { Modal } from './Modal'
import { Button } from './Button'
export function ConfirmForm({ confirm, onSubmit, ...props }: ComponentProps<'form'> & { confirm: boolean }) {
 const [open, setOpen] = useState(false)
 const pending = useRef<FormEvent<HTMLFormElement> | null>(null)
 return <><form {...props} onSubmit={(event) => { event.preventDefault(); if (confirm) { pending.current = event; setOpen(true) } else onSubmit?.(event) }} /><Modal open={open} title="Save changes?" size="sm" onClose={() => setOpen(false)}><p className="text-sm text-slate-600">Confirm saving your changes to this record.</p><div className="mt-4 flex justify-end gap-2"><Button variant="secondary" onClick={() => setOpen(false)}>Cancel</Button><Button onClick={() => { setOpen(false); if (pending.current) onSubmit?.(pending.current) }}>Save changes</Button></div></Modal></>
}
