import { TablePageSkeleton } from '../../components/ui/PageSkeletons'
import { useEffect, useState } from 'react'
import { api } from '../../core/apiClient'
import { DataTable } from '../../components/ui/DataTable'
type Lookup = { id: string; name: string }
type Enrollment = Record<string, unknown> & { id: string; enrollment_id: string; academic_session_id: string; class_id: string; section_id: string | null; roll_no: number; status: string }
export function StudentHistory({ studentId, sessions, classes, sections }: { studentId: string; sessions: Lookup[]; classes: Lookup[]; sections: Lookup[] }) {
 const [loading,setLoading]=useState(true)
 const [rows, setRows] = useState<Enrollment[]>([])
 useEffect(() => { let cancelled = false; setLoading(true); setRows([]); void api<Enrollment[]>(`/school/students/${studentId}/enrollments`).then((data) => { if (!cancelled) setRows(data) }).catch(() => undefined).finally(()=>{if(!cancelled)setLoading(false)}); return () => { cancelled = true } }, [studentId])
 if(loading) return <TablePageSkeleton header={false} columns={5} rows={3}/>
 return <section className="mt-5"><h3 className="mb-3 text-sm font-medium">Session enrollment history</h3><DataTable rows={rows} searchable={false} filtersEnabled={false} columns={[{ key: 'academic_session_id', label: 'Session', render: (r) => sessions.find((s) => s.id === r.academic_session_id)?.name ?? '-' }, { key: 'class_id', label: 'Class / Section', render: (r) => `${classes.find((c) => c.id === r.class_id)?.name ?? '-'} / ${sections.find((s) => s.id === r.section_id)?.name ?? '-'}` }, { key: 'roll_no', label: 'Roll' }, { key: 'display_status', label: 'Status', render: (r) => String(r.display_status ?? '-').replace('_', ' ') }, { key: 'promotion_action', label: 'Rollover outcome', render: (r) => String(r.promotion_action ?? '-').replace('_', ' ') }]} /></section>
}
