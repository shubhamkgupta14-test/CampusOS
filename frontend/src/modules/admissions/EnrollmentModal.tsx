import { Dropdown } from '../../components/ui/Dropdown'
import { useState, type FormEvent } from 'react'
import { Modal } from '../../components/ui/Modal'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { StudentInformationFields } from './StudentInformationFields'
import { informationDraft, type InformationDraft } from './studentProfile'

type Lookup = { id: string; name: string; class_id?: string; is_active?: boolean; end_date?: string }
type Placement = { academic_session_id: string; class_id: string; section_id: string; roll_no: string }
export function EnrollmentModal({ name, guardian, guardianPhone, placement, classes, sessions, sections, busy, onPlacement, onRoll, onSubmit, onClose }: {
  name: string; guardian: string; guardianPhone: string; placement: Placement; classes: Lookup[]; sessions: Lookup[]; sections: Lookup[]; busy: boolean
  onPlacement: (key: 'academic_session_id' | 'class_id' | 'section_id', value: string) => void; onRoll: (value: string) => void
  onSubmit: (details: InformationDraft) => Promise<void>; onClose: () => void
}) {
  const [step, setStep] = useState(0)
  const [details, setDetails] = useState(() => ({ ...informationDraft(), full_name: name, guardian_name: guardian, guardian_phone: guardianPhone }))
  function submit(event: FormEvent) { event.preventDefault(); if (!step) setStep(1); else void onSubmit(details) }
  function choice(label: string, key: 'academic_session_id' | 'class_id' | 'section_id', options: Lookup[], optional = false) {
    return <label className="text-xs font-medium text-slate-600">{label}<Dropdown className="mt-1 h-9 w-full rounded-lg border bg-white px-3 text-sm" required={!optional} value={placement[key]} onChange={(event) => onPlacement(key, event.target.value)}><option value="">{optional ? '- (no section)' : 'Select'}</option>{options.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</Dropdown></label>
  }
  return <Modal open title={`Enroll student · ${name}`} onClose={() => { if (!busy) onClose() }} size="lg">
    <div className="mb-5 flex items-center gap-3 text-xs"><span className={`rounded-full px-3 py-1.5 ${step === 0 ? 'bg-[var(--color-primary)] text-white' : 'bg-slate-100 text-slate-600'}`}>1 · Academic placement</span><span className={`rounded-full px-3 py-1.5 ${step === 1 ? 'bg-[var(--color-primary)] text-white' : 'bg-slate-100 text-slate-600'}`}>2 · Student and family details</span></div>
    <form onSubmit={submit}><fieldset disabled={busy}>
      {!step ? <div className="grid gap-4 sm:grid-cols-2">{choice('Academic session', 'academic_session_id', sessions.filter((item) => item.is_active && (item.end_date ?? '') >= new Date().toLocaleDateString('en-CA')))}{choice('Class', 'class_id', classes)}{choice('Section (optional)', 'section_id', sections.filter((item) => item.class_id === placement.class_id), true)}<label className="text-xs font-medium text-slate-600">Roll number<Input className="mt-1" type="number" min={1} required value={placement.roll_no} onChange={(event) => onRoll(event.target.value)} /></label></div> : <><p className="mb-4 text-xs text-slate-500">Fields marked * are required. Other new details can be added later.</p><StudentInformationFields value={details} onChange={setDetails} /></>}
      <div className="mt-5 flex items-center justify-between gap-2">{step ? <Button type="button" variant="ghost" onClick={() => setStep(0)}>Back</Button> : <span />}<div className="flex gap-2"><Button type="button" variant="secondary" onClick={onClose}>Cancel</Button><Button disabled={busy}>{busy ? 'Enrolling...' : step ? 'Complete enrollment' : 'Next'}</Button></div></div>
    </fieldset></form>
  </Modal>
}
