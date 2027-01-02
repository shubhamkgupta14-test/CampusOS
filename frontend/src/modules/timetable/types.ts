export type Lookup = { id: string; name: string; class_id?: string; is_active?: boolean; end_date?: string }
export type Teacher = { id: string; full_name: string; subject_ids: string[]; eligible_class_sections?:Array<{class_id:string;section_id:string|null}>|null; eligible_class_ids?: string[] | null }
export type Scope = { class_id: string; section_id: string | null; label: string }
export type Slot = { id: string; class_id: string; section_id: string | null; class_name: string; section_name: string | null; subject_id: string; subject_name: string; teacher_name: string; teacher_id: string; weekday: number; period_number: number; start_minute: number; end_minute: number }
export type Plan = { class_id: string; section_id: string | null; weekdays: number[]; periods_per_day: number; start_minute: number; period_duration: number; schedule_mode?: 'DAILY' | 'WEEKLY'; lunch_after_period?: number | null; lunch_duration?: number }
export type Cell = Scope & { weekday: number; period_number: number; slot?: Slot; plan: Plan }
export const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
export const time = (minutes: number) => `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`
export const groupKey = (item: { class_id: string; section_id: string | null }) => `${item.class_id}:${item.section_id ?? ''}`
export function schoolScopes(classes: Lookup[], sections: Lookup[]): Scope[] {
  return classes.flatMap<Scope>((schoolClass) => {
    const groups = sections.filter((section) => section.class_id === schoolClass.id)
    return groups.length ? groups.map((section) => ({ class_id: schoolClass.id, section_id: section.id, label: `Class ${schoolClass.name} / ${section.name}` })) : [{ class_id: schoolClass.id, section_id: null, label: `Class ${schoolClass.name} / -` }]
  })
}
export function periodWindows(plan: Plan) {
  return Array.from({ length: plan.periods_per_day }, (_, index) => {
    const lunch = plan.lunch_after_period && index >= plan.lunch_after_period ? plan.lunch_duration ?? 0 : 0
    return { period_number: index + 1, start_minute: plan.start_minute + index * plan.period_duration + lunch, end_minute: plan.start_minute + (index + 1) * plan.period_duration + lunch }
  })
}
