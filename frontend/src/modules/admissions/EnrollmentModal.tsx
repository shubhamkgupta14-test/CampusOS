import { FieldLabel } from '../../components/ui/FieldLabel'
import { Dropdown } from '../../components/ui/Dropdown'
import type { FormEvent } from 'react'
import { Modal } from '../../components/ui/Modal'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'

type Lookup = { id: string; name: string; class_id?: string; is_active?: boolean; end_date?: string }
type Placement = { academic_session_id: string; class_id: string; section_id: string; roll_no: string }
export function EnrollmentModal({ name, guardian, guardianPhone, placement, classes, sessions, sections, busy, onPlacement, onRoll, onSubmit, onClose }: {
  name: string; guardian: string; guardianPhone: string; placement: Placement; classes: Lookup[]; sessions: Lookup[]; sections: Lookup[]; busy: boolean
  onPlacement: (key: 'academic_session_id' | 'class_id' | 'section_id', value: string) => void; onRoll: (value: string) => void
  onSubmit: () => Promise<void>; onClose: () => void
}) {
  function submit(event:FormEvent){event.preventDefault();void onSubmit()}
  function choice(label: string, key: 'academic_session_id' | 'class_id' | 'section_id', options: Lookup[], optional = false) {
    return <FieldLabel className="text-xs font-medium text-slate-600">{label}<Dropdown className="mt-1 h-9 w-full rounded-lg border bg-white px-3 text-sm" required={!optional} value={placement[key]} onChange={(event) => onPlacement(key, event.target.value)}><option value="">{optional ? '- (no section)' : 'Select'}</option>{options.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</Dropdown></FieldLabel>
  }
  return <Modal open title={`Final enrollment - ${name}`} onClose={()=>{if(!busy)onClose()}} size="md"><p className="mb-4 text-xs text-slate-500">Guardian: {guardian} / {guardianPhone}</p><form onSubmit={submit}><fieldset disabled={busy} className="space-y-4">{choice('Academic session','academic_session_id',sessions.filter(s=>s.is_active&&(s.end_date??'')>=new Date().toLocaleDateString('en-CA')))}<div className="grid grid-cols-1 gap-3 sm:grid-cols-2">{choice('Class','class_id',classes)}{choice('Section (optional)','section_id',sections.filter(s=>s.class_id===placement.class_id),true)}</div><FieldLabel className="block text-xs text-slate-600">Suggested roll number<Input type="number" min={1} required value={placement.roll_no} onChange={e=>onRoll(e.target.value)} className="mt-1"/></FieldLabel><div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={onClose}>Cancel</Button><Button disabled={busy}>{busy?'Enrolling...':'Complete enrollment'}</Button></div></fieldset></form></Modal>
}
