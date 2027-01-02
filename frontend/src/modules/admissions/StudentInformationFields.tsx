import { FieldLabel } from '../../components/ui/FieldLabel'
import { Dropdown } from '../../components/ui/Dropdown'
import type { ReactNode } from 'react'
import { Input } from '../../components/ui/Input'
import type { InformationDraft, ProfileField } from './studentProfile'
import { PreviousSchoolsForm } from './PreviousSchoolsForm'

export function InformationSection({ title, children }: { title: string; children: ReactNode }) {
  return <section className="rounded-xl border border-slate-200 bg-white p-4"><h2 className="mb-4 text-sm font-semibold text-slate-800">{title}</h2><div className="grid grid-cols-1 gap-4 sm:grid-cols-2">{children}</div></section>
}

export function StudentInformationFields({ value, onChange, mandatory = true }: { value: InformationDraft; onChange: (value: InformationDraft) => void; mandatory?: boolean }) {
  const update = (key: ProfileField, text: string) => onChange({ ...value, profile: { ...value.profile, [key]: text } })
  function field(key: ProfileField, label: string, required = false, aadhaar = false, long = false) {
    return <FieldLabel className={`block text-xs font-medium text-slate-600 ${long ? 'sm:col-span-2' : ''}`} key={key}>{label}{required && mandatory ? ' *' : ''}<Input className="mt-1" value={value.profile[key]} required={required && mandatory} inputMode={aadhaar ? 'numeric' : key === 'emergency_contact_phone' ? 'tel' : undefined} pattern={aadhaar ? '[0-9]{12}' : key === 'emergency_contact_phone' ? '\\+?[0-9 ()-]{7,20}' : undefined} minLength={required && !aadhaar && key !== 'emergency_contact_phone' ? 2 : undefined} maxLength={aadhaar ? 12 : long ? 1000 : key === 'emergency_contact_phone' ? 20 : 160} placeholder={aadhaar ? '12-digit Aadhaar number' : undefined} onChange={(event) => update(key, event.target.value)} /></FieldLabel>
  }
  return <div className="space-y-4">
    <InformationSection title="Student information">
      <FieldLabel className="text-xs font-medium text-slate-600">Student name<Input className="mt-1" required minLength={2} maxLength={160} value={value.full_name} onChange={(event) => onChange({ ...value, full_name: event.target.value })} /></FieldLabel>
      {field('aadhaar', 'Student Aadhaar', true, true)}
      <FieldLabel className="text-xs font-medium text-slate-600">Date of birth<Input className="mt-1" type="date" value={value.dob} onChange={(event) => onChange({ ...value, dob: event.target.value })} /></FieldLabel>
      <FieldLabel className="text-xs font-medium text-slate-600">Gender<Dropdown className="mt-1 h-9 w-full rounded-lg border bg-white px-3 text-sm" value={value.gender} onChange={(event) => onChange({ ...value, gender: event.target.value })}><option value="">Not specified</option><option value="MALE">Male</option><option value="FEMALE">Female</option><option value="OTHER">Other</option></Dropdown></FieldLabel>
    </InformationSection>
    <InformationSection title="Parents and guardian">
      {field('father_name', 'Father’s name', true)}{field('father_aadhaar', 'Father’s Aadhaar', true, true)}
      {field('mother_name', 'Mother’s name', true)}{field('mother_aadhaar', 'Mother’s Aadhaar (optional)', false, true)}
      <FieldLabel className="text-xs font-medium text-slate-600">Guardian name<Input className="mt-1" required minLength={2} maxLength={160} value={value.guardian_name} onChange={(event) => onChange({ ...value, guardian_name: event.target.value })} /></FieldLabel>
      <FieldLabel className="text-xs font-medium text-slate-600">Guardian phone<Input className="mt-1" required minLength={5} maxLength={30} type="tel" value={value.guardian_phone} onChange={(event) => onChange({ ...value, guardian_phone: event.target.value })} /></FieldLabel>
    </InformationSection>
    <InformationSection title="Address and medical information">
      {field('address', 'Residential address', false, false, true)}
      <FieldLabel className="text-xs font-medium text-slate-600">Blood group<Dropdown className="mt-1 h-9 w-full rounded-lg border bg-white px-3 text-sm" value={value.profile.blood_group} onChange={(event) => update('blood_group', event.target.value)}><option value="">Not provided</option>{['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map((group) => <option key={group}>{group}</option>)}</Dropdown></FieldLabel>
    </InformationSection>
    <InformationSection title="Emergency contact">{field('emergency_contact_name', 'Contact name', true)}{field('emergency_contact_phone', 'Contact phone', true)}</InformationSection>
    <PreviousSchoolsForm rows={value.profile.previous_schools} onChange={(rows) => onChange({ ...value, profile: { ...value.profile, previous_schools: rows } })} />
  </div>
}
