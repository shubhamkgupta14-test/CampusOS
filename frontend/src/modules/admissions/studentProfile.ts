export const profileFields = ['aadhaar', 'father_name', 'father_aadhaar', 'mother_name', 'mother_aadhaar', 'address', 'blood_group', 'emergency_contact_name', 'emergency_contact_phone', 'previous_school_name', 'previous_school_address', 'previous_class', 'previous_marks'] as const
export type ProfileField = typeof profileFields[number]
export type ProfileData = Record<ProfileField, string | null>
export type InformationDraft = { full_name: string; gender: string; dob: string; guardian_name: string; guardian_phone: string; profile: Record<ProfileField, string> }
export type ResultRecord = Record<string, unknown> & { id: string; enrollment_id: string; subject_id: string; subject_name: string; assessment_name: string; marks_obtained: string; maximum_marks: string; remarks: string }
export type AcademicRecord = { id: string; academic_session_id: string; session_name: string; start_date: string; end_date: string; is_active: boolean; class_id: string; class_name: string; section_id: string | null; section_name: string | null; roll_no: number; status: string; remarks: string; marks_obtained: string | null; maximum_marks: string | null; percentage: string | null; results: ResultRecord[] }
export type StudentProfile = { id: string; admission_no: string; full_name: string; gender: string | null; dob: string | null; guardian_name: string; guardian_phone: string; profile: Partial<ProfileData>; profile_complete: boolean; enrollments: AcademicRecord[]; siblings: Array<{ id: string; full_name: string; admission_no: string; class_name: string | null; section_name: string | null; session_name: string | null }> }

export function informationDraft(student?: Pick<StudentProfile, 'full_name' | 'gender' | 'dob' | 'guardian_name' | 'guardian_phone' | 'profile'>): InformationDraft {
  return { full_name: student?.full_name ?? '', gender: student?.gender ?? '', dob: student?.dob ?? '', guardian_name: student?.guardian_name ?? '', guardian_phone: student?.guardian_phone ?? '', profile: Object.fromEntries(profileFields.map((key) => [key, student?.profile[key] ?? ''])) as InformationDraft['profile'] }
}
export function informationPayload(draft: InformationDraft) {
  return { ...draft, gender: draft.gender || null, dob: draft.dob || null, profile: Object.fromEntries(profileFields.map((key) => [key, draft.profile[key].trim() || null])) }
}
export const placementLabel = (record: { class_name: string | null; section_name: string | null }) => `${record.class_name ?? '-'} / ${record.section_name ?? '-'}`
export const statusLabel = (status: string) => status.replaceAll('_', ' ').toLowerCase().replace(/^./, (value) => value.toUpperCase())

export function assessmentGroups(results: ResultRecord[]) {
  const groups = new Map<string, ResultRecord[]>()
  for (const result of results) groups.set(result.assessment_name, [...(groups.get(result.assessment_name) ?? []), result])
  return [...groups].map(([name, rows]) => ({ name, rows, obtained: rows.reduce((sum, row) => sum + Number(row.marks_obtained), 0), maximum: rows.reduce((sum, row) => sum + Number(row.maximum_marks), 0) }))
}
