import { FieldLabel } from '../../components/ui/FieldLabel'
import { AttendanceSummarySkeleton } from '../../components/ui/PageSkeletons'
import { useEffect, useState } from 'react'
import { api } from '../../core/apiClient'
import { DonutChart } from '../core_setup/DashboardWidgets'
import { Badge } from '../../components/ui/Badge'
const colors=['#10b981','#f43f5e','#f59e0b','#8b5cf6']
export function StudentAttendanceTab({studentId}:{studentId:string}){
 const [loading,setLoading]=useState(true)
 const [month,setMonth]=useState(new Date().toLocaleDateString('en-CA').slice(0,7)),[rows,setRows]=useState<{date:string;status:string}[]>([])
 useEffect(()=>{let cancelled=false;setLoading(true);setRows([]);void api<typeof rows>(`/school/students/${studentId}/attendance?month=${month}-01`).then(data=>{if(!cancelled)setRows(data)}).catch(()=>undefined).finally(()=>{if(!cancelled)setLoading(false)});return()=>{cancelled=true}},[studentId,month])
 const segments=['PRESENT','ABSENT','LATE','HALFDAY'].map((status,i)=>({label:status==='HALFDAY'?'Half-day':status[0]+status.slice(1).toLowerCase(),value:rows.filter(row=>row.status===status).length,color:colors[i]}))
 if(loading) return <AttendanceSummarySkeleton/>
 return <section className="space-y-4"><FieldLabel className="block max-w-xs text-xs text-slate-500">Month<input aria-label="Attendance month" type="month" required className="mt-1 h-9 w-full rounded-lg border bg-white px-3" value={month} onChange={e=>{if(e.target.value)setMonth(e.target.value)}}/></FieldLabel><div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">{segments.map(segment=><div key={segment.label} className="rounded-xl border bg-white p-4"><span className="text-xs text-slate-500">{segment.label}</span><p className="mt-2 text-xl font-semibold" style={{color:segment.color}}>{segment.value}</p></div>)}</div><div className="rounded-xl border bg-white p-5"><h2 className="mb-4 text-sm font-semibold">Monthly attendance · {rows.length} recorded days</h2><DonutChart title="Monthly attendance" segments={segments}/><p className="mt-3 text-xs text-slate-500">Attendance rate: {rows.length?Math.round((rows.filter(r=>r.status==='PRESENT'||r.status==='LATE').length+rows.filter(r=>r.status==='HALFDAY').length*0.5)/rows.length*100):0}% of recorded days. Unmarked days are excluded.</p></div><div className="flex flex-wrap gap-2 rounded-xl border bg-white p-4">{rows.map(row=><span key={row.date} className="rounded-lg border p-2 text-xs">{row.date} <Badge tone={row.status==='PRESENT'?'success':row.status==='ABSENT'?'danger':'warning'}>{row.status}</Badge></span>)}{!rows.length&&<p className="text-sm text-slate-500">No attendance recorded for this month.</p>}</div></section>
}
