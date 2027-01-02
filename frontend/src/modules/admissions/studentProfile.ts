export const profileFields = ['aadhaar', 'father_name', 'father_aadhaar', 'mother_name', 'mother_aadhaar', 'address', 'blood_group', 'emergency_contact_name', 'emergency_contact_phone', 'previous_school_name', 'previous_school_address', 'previous_class', 'previous_marks'] as const
export type ProfileField = typeof profileFields[number]
export type PreviousSchool = { school_name: string; address?: string | null; class_name?: string | null; start_year?: number | null; end_year?: number | null; marks?: string | null }
export type SchoolDraft = { school_name: string; address: string; class_name: string; start_year: string; end_year: string; marks: string }
export type ProfileData = Record<ProfileField, string | null> & { previous_schools?: PreviousSchool[] | null }
export type InformationDraft = { full_name: string; gender: string; dob: string; guardian_name: string; guardian_phone: string; profile: Record<ProfileField, string> & { previous_schools: SchoolDraft[] } }
export type ResultRecord = Record<string, unknown> & { id: string; enrollment_id: string; subject_id: string; subject_name: string; assessment_name: string; marks_obtained: string; maximum_marks: string; remarks: string }
export type AcademicRecord = { id: string; academic_session_id: string; session_name: string; start_date: string; end_date: string; is_active: boolean; class_id: string; class_name: string; section_id: string | null; section_name: string | null; roll_no: number; status: string; remarks: string; marks_obtained: string | null; maximum_marks: string | null; percentage: string | null; results: ResultRecord[]; assessment_names?:string[] }
export type StudentProfile = { id: string; admission_no: string; full_name: string; gender: string | null; dob: string | null; guardian_name: string; guardian_phone: string; profile: Partial<ProfileData>; profile_complete: boolean; enrollments: AcademicRecord[]; siblings: Array<{ id: string; full_name: string; admission_no: string; class_name: string | null; section_name: string | null; session_name: string | null }> }

export function informationDraft(student?: Pick<StudentProfile, 'full_name' | 'gender' | 'dob' | 'guardian_name' | 'guardian_phone' | 'profile'>): InformationDraft {
  return { full_name: student?.full_name ?? '', gender: student?.gender ?? '', dob: student?.dob ?? '', guardian_name: student?.guardian_name ?? '', guardian_phone: student?.guardian_phone ?? '', profile: { ...Object.fromEntries(profileFields.map((key) => [key, student?.profile[key] ?? ''])), previous_schools: previousSchools(student?.profile ?? {}).map((item) => ({ school_name: item.school_name, address: item.address ?? '', class_name: item.class_name ?? '', start_year: item.start_year?.toString() ?? '', end_year: item.end_year?.toString() ?? '', marks: item.marks ?? '' })) } as InformationDraft['profile'] }
}
export function informationPayload(draft: InformationDraft) {
  const schools = draft.profile.previous_schools.map((item) => ({ ...item, school_name: item.school_name.trim(), start_year: item.start_year ? Number(item.start_year) : null, end_year: item.end_year ? Number(item.end_year) : null }))
  const first = schools[0]
  const profile = { ...Object.fromEntries(profileFields.map((key) => [key, draft.profile[key].trim() || null])), previous_school_name: first?.school_name || null, previous_school_address: first?.address || null, previous_class: first?.class_name || null, previous_marks: first?.marks || null, previous_schools: schools } as ProfileData
  return { ...draft, gender: draft.gender || null, dob: draft.dob || null, profile }
}
export function previousSchools(profile: Partial<ProfileData>): PreviousSchool[] {
  if (Array.isArray(profile.previous_schools)) return profile.previous_schools
  return profile.previous_school_name ? [{ school_name: profile.previous_school_name, address: profile.previous_school_address, class_name: profile.previous_class, marks: profile.previous_marks }] : []
}
export const placementLabel = (record: { class_name: string | null; section_name: string | null }) => `${record.class_name ?? '-'} / ${record.section_name ?? '-'}`
export const statusLabel = (status: string) => status.replaceAll('_', ' ').toLowerCase().replace(/^./, (value) => value.toUpperCase())

export function assessmentGroups(results: ResultRecord[]) {
  const groups = new Map<string, ResultRecord[]>()
  for (const result of results) groups.set(result.assessment_name, [...(groups.get(result.assessment_name) ?? []), result])
  return [...groups].map(([name, rows]) => ({ name, rows, obtained: rows.reduce((sum, row) => sum + Number(row.marks_obtained), 0), maximum: rows.reduce((sum, row) => sum + Number(row.maximum_marks), 0) }))
}
