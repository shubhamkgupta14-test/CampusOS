import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Eye, EyeOff } from 'lucide-react'
import { Button } from '../../components/ui/Button'
import { InformationSection } from './StudentInformationFields'
import { placementLabel, type StudentProfile } from './studentProfile'

export function DetailValue({ label, value }: { label: string; value: string | number | null | undefined }) {
  return <div><dt className="text-xs text-slate-500">{label}</dt><dd className="mt-1 whitespace-pre-wrap break-words text-sm text-slate-800">{value || 'Not provided'}</dd></div>
}
export function StudentInfo({ student }: { student: StudentProfile }) {
  const [reveal, setReveal] = useState(false)
  const profile = student.profile
  const aadhaar = (value?: string | null) => value ? reveal ? value : `•••• •••• ${value.slice(-4)}` : null
  return <div className="space-y-4">
    <div className="flex justify-end"><Button size="sm" variant="ghost" onClick={() => setReveal(!reveal)}>{reveal ? <EyeOff size={14} className="mr-2" /> : <Eye size={14} className="mr-2" />}{reveal ? 'Hide Aadhaar numbers' : 'Show Aadhaar numbers'}</Button></div>
    <InformationSection title="Student information"><DetailValue label="Full name" value={student.full_name} /><DetailValue label="Admission number" value={student.admission_no} /><DetailValue label="Student Aadhaar" value={aadhaar(profile.aadhaar)} /><DetailValue label="Date of birth" value={student.dob ? new Date(`${student.dob}T00:00:00`).toLocaleDateString() : null} /><DetailValue label="Gender" value={student.gender ? student.gender[0] + student.gender.slice(1).toLowerCase() : null} /></InformationSection>
    <InformationSection title="Parents and guardian"><DetailValue label="Father’s name" value={profile.father_name} /><DetailValue label="Father’s Aadhaar" value={aadhaar(profile.father_aadhaar)} /><DetailValue label="Mother’s name" value={profile.mother_name} /><DetailValue label="Mother’s Aadhaar" value={aadhaar(profile.mother_aadhaar)} /><DetailValue label="Guardian name" value={student.guardian_name} /><DetailValue label="Guardian phone" value={student.guardian_phone} /></InformationSection>
    <InformationSection title="Address and medical information"><DetailValue label="Residential address" value={profile.address} /><DetailValue label="Blood group" value={profile.blood_group} /></InformationSection>
    <InformationSection title="Emergency contact"><DetailValue label="Contact name" value={profile.emergency_contact_name} /><DetailValue label="Contact phone" value={profile.emergency_contact_phone} /></InformationSection>
    <InformationSection title="Previous education"><DetailValue label="Previous school" value={profile.previous_school_name} /><DetailValue label="School address" value={profile.previous_school_address} /><DetailValue label="Last class attended" value={profile.previous_class} /><DetailValue label="Previous results / percentage" value={profile.previous_marks} /></InformationSection>
    <section className="rounded-xl border bg-white p-4"><h2 className="text-sm font-semibold">Siblings</h2><p className="mt-1 text-xs text-slate-500">Matched automatically using either parent’s Aadhaar within this school.</p>{student.siblings.length ? <div className="mt-4 grid gap-3 sm:grid-cols-2">{student.siblings.map((sibling) => <Link key={sibling.id} to={`/students/${sibling.id}`} className="rounded-lg border p-3 transition hover:border-[var(--color-primary)] hover:shadow-sm"><p className="text-sm font-medium text-[var(--color-primary)]">{sibling.full_name}</p><p className="mt-1 text-xs text-slate-500">{sibling.admission_no}</p><p className="mt-1 text-xs text-slate-600">{sibling.session_name ?? 'No enrollment'} · Class {placementLabel(sibling)}</p></Link>)}</div> : <p className="mt-4 text-sm text-slate-500">{profile.father_aadhaar || profile.mother_aadhaar ? 'No sibling records found.' : 'Add a parent’s Aadhaar to find sibling records.'}</p>}</section>
  </div>
}
