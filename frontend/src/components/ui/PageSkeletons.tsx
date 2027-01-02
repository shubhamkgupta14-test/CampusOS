import { MigrationSkeleton } from '../../modules/migration/MigrationSkeleton'
import type { ReactNode } from 'react'
import { Skeleton } from './Skeleton'

function Loading({ label, children }: { label: string; children: ReactNode }) {
  return <div role="status" aria-label={label} aria-busy="true" className="space-y-5"><span className="sr-only">{label}</span><div aria-hidden="true">{children}</div></div>
}
function Header() {
  return <div className="mb-5 flex min-h-[52px] min-w-0 flex-wrap items-start justify-between gap-3"><div className="min-w-0 flex-1 space-y-2"><Skeleton className="h-7 w-48 max-w-full"/><Skeleton className="h-4 w-72 max-w-full"/></div><Skeleton className="h-9 w-28"/></div>
}
function Cards({ count = 4 }: { count?: number }) {
  return <div className={`mb-5 grid grid-cols-2 gap-3 ${count===2?'lg:grid-cols-2':count===3?'lg:grid-cols-3':count===5?'md:grid-cols-5':count===6?'md:grid-cols-3 xl:grid-cols-6':'lg:grid-cols-4'}`}>{Array.from({length:count},(_,i)=><div key={i} className="h-[104px] space-y-2 rounded-xl border border-slate-200 bg-white p-4"><div className="flex justify-between"><Skeleton className="h-4 w-24"/><Skeleton className="h-8 w-8 rounded-lg"/></div><Skeleton className="h-7 w-16"/></div>)}</div>
}
function Toolbar({ search = true, controls = 0 }: { search?: boolean; controls?: number }) {
  return <div className="flex min-h-[92px] flex-wrap items-end gap-3 border-b p-4">{search&&<div className="w-full min-w-0 flex-1 sm:min-w-[240px] sm:max-w-sm space-y-1"><Skeleton className="h-3 w-14"/><Skeleton className="h-10 w-full"/></div>}{Array.from({length:controls},(_,i)=><div key={i} className="w-full min-w-0 space-y-1 sm:w-auto sm:min-w-[180px]"><Skeleton className="h-3 w-16"/><Skeleton className="h-10 w-full"/></div>)}<Skeleton className="ml-auto h-9 w-20"/></div>
}
function Rows({ columns, rows, sticky = false }: { columns: number; rows: number; sticky?: boolean }) {
  return <div className="overflow-x-auto"><div style={{minWidth:sticky?Math.max(1000,columns*120):columns*100}}><div className="flex h-[37px] items-center gap-5 border-b bg-slate-50 px-4">{Array.from({length:columns},(_,i)=><Skeleton key={i} className="h-3 flex-1"/>)}</div>{Array.from({length:rows},(_,r)=><div key={r} className="flex h-[45px] items-center gap-5 border-b px-4 last:border-0">{Array.from({length:columns},(_,c)=><div key={c} className={`flex-1 ${sticky&&c===0?'sticky left-0 bg-white':''}`}><Skeleton className={`h-4 ${c===0?'w-4/5':'w-3/5'}`}/></div>)}</div>)}</div></div>
}
function Footer() { return <div className="flex min-h-[57px] flex-wrap items-center justify-between gap-3 border-t p-3"><Skeleton className="h-4 w-28"/><Skeleton className="h-8 w-20"/><Skeleton className="h-8 w-40"/></div> }
export function TablePageSkeleton({ columns = 5, rows = 8, variant = 'table', header = true }: { columns?: number; rows?: number; variant?: 'table'|'classes'|'subjects'|'admissions'|'audit'|'explorer'|'documents'|'sessions'|'students'|'teachers'|'events'|'certificates'|'uploads'|'teacher-options'; header?: boolean }) {
  if(variant==='teacher-options')return <Loading label="Loading teacher options"><div className="overflow-hidden rounded-lg border bg-white"><Rows columns={columns} rows={rows}/></div></Loading>
  return <Loading label={`Loading ${variant==='table'?'records':variant}`}>
    {header&&<Header/>}{variant==='classes'&&<Cards count={2}/>} {variant==='admissions'&&<Cards count={5}/>}
    {variant==='explorer'&&<div className="mb-4 grid gap-3 rounded-xl border bg-white p-4 sm:grid-cols-[240px_1fr]"><Skeleton className="h-14"/><Skeleton className="h-14"/></div>}
    {variant==='documents'&&<Cards count={3}/>}
    <div className="overflow-hidden rounded-xl border border-slate-200 bg-white"><Toolbar search={variant!=='explorer'} controls={['classes','sessions','students','teachers','admissions','certificates'].includes(variant)?(variant==='certificates'?3:2):variant==='events'?1:0}/><Rows columns={columns} rows={rows}/><Footer/></div>
  </Loading>
}
export function DashboardSkeleton({ role = 'GLOBAL_ADMIN' }: { role?: string }) {
  const full=['ROOT','GLOBAL_ADMIN','VIEWER'].includes(role)
  return <Loading label="Loading dashboard"><Header/><Cards count={full?4:3}/>{role==='ROOT'?<><Skeleton className="mb-3 h-5 w-36"/><div className="rounded-xl border bg-white"><Toolbar/><Rows columns={4} rows={5}/><Footer/></div></>:<>
    {role==='GLOBAL_ADMIN'&&<div className="mb-4 flex h-[78px] items-center justify-between rounded-xl border bg-white p-4"><div className="space-y-2"><Skeleton className="h-4 w-28"/><Skeleton className="h-3 w-72"/></div><Skeleton className="h-9 w-40"/></div>}{role==='ACADEMIC_CONTROLLER'&&<div className="mb-5 h-[188px] space-y-4 rounded-xl border bg-white p-5"><Skeleton className="h-5 w-60"/><div className="grid grid-cols-4 gap-3">{[0,1,2,3].map(i=><Skeleton key={i} className="h-16"/>)}</div></div>}{role!=='ACADEMIC_CONTROLLER'&&<div className={`mb-5 space-y-4 rounded-xl border bg-white ${full?'h-32 p-5':role==='CLASS_TEACHER'?'h-[104px] p-4':'h-16 p-3'}`}>{(full||role==='CLASS_TEACHER')&&<Skeleton className="h-4 w-48"/>}<div className="flex gap-4">{Array.from({length:full?5:3},(_,i)=><Skeleton key={i} className="h-10 flex-1"/>)}</div></div>}
    <div className="grid gap-5 lg:grid-cols-2"><div className="min-h-[364px] space-y-5 rounded-xl border bg-white p-5"><Skeleton className="h-5 w-40"/>{['FEE_COLLECTOR','CLASS_TEACHER','GLOBAL_ADMIN','VIEWER'].includes(role)?<div className="flex h-64 items-center justify-center gap-6"><Skeleton className="h-44 w-44 rounded-full"/><div className="space-y-4"><Skeleton className="h-4 w-24"/><Skeleton className="h-4 w-24"/><Skeleton className="h-4 w-24"/></div></div>:<Rows columns={3} rows={5}/>}</div>{full?<div className="min-h-[364px] space-y-5 rounded-xl border bg-white p-5"><Skeleton className="h-5 w-40"/><div className="flex h-64 items-center justify-center gap-6"><Skeleton className="h-44 w-44 rounded-full"/><div className="space-y-4">{[0,1,2,3].map(i=><Skeleton key={i} className="h-4 w-24"/>)}</div></div></div>:<CalendarSkeleton/>}</div>
    {full&&<div className="mt-5 grid gap-5 lg:grid-cols-2"><CalendarSkeleton/><div className="min-h-[364px] rounded-xl border bg-white p-5"><Skeleton className="mb-4 h-5 w-40"/><Rows columns={3} rows={5}/></div></div>}
  </>}</Loading>
}
function CalendarSkeleton() {
  return <div className="min-h-[364px] space-y-4 rounded-xl border bg-white p-5"><Skeleton className="h-5 w-44"/><div className="grid grid-cols-7 gap-1">{Array.from({length:35},(_,i)=><Skeleton key={i} className="h-8"/>)}</div><Skeleton className="h-10"/><Skeleton className="h-10"/></div>
}
export function RegisterGridSkeleton({ variant = 'fees', header = true, columns, teacher = false }: {teacher?:boolean; variant?: 'fees'|'attendance'|'timetable'; header?: boolean; columns?: number }) {
  return <Loading label={`Loading ${variant} register`}>{header&&<Header/>}{variant!=='attendance'&&<Cards count={variant==='timetable'?3:4}/>}<div className="overflow-hidden rounded-xl border bg-white"><Toolbar search={variant!=='timetable'} controls={teacher?1:variant==='timetable'?2:3}/><Rows columns={columns??(variant==='timetable'?8:variant==='attendance'?new Date().getDate()+1:20)} rows={variant==='timetable'?6:8} sticky/><Footer/></div></Loading>
}
export function FormSettingsSkeleton({ variant = 'settings', header = true }: { variant?: 'settings'|'profile'|'lifecycle'|'promotion'|'auth'; header?: boolean }) {
  return <Loading label={`Loading ${variant}`}>{header&&<Header/>}{variant==='settings'&&<div className="mb-5 flex gap-2">{[0,1,2].map(i=><Skeleton key={i} className="h-9 w-36"/>)}</div>}<div className={`grid gap-5 ${variant==='profile'?'max-w-5xl lg:grid-cols-[240px_minmax(0,1fr)]':variant==='promotion'?'lg:grid-cols-2':'max-w-2xl'}`}>
    {variant==='profile'&&<div className="min-h-[440px] space-y-6 rounded-xl border bg-white p-5"><Skeleton className="mx-auto h-14 w-14 rounded-full"/>{Array.from({length:4},(_,i)=><Skeleton key={i} className="h-9"/>)}</div>}
    {Array.from({length:variant==='promotion'?2:1},(_,i)=><div key={i} className="space-y-5 rounded-xl border bg-white p-5"><Skeleton className="h-6 w-40"/><div className={`grid gap-5 ${variant==='promotion'?'':'sm:grid-cols-2'}`}>{Array.from({length:variant==='promotion'?3:variant==='settings'?8:6},(_,n)=><div key={n} className="space-y-2"><Skeleton className="h-3 w-24"/><Skeleton className="h-9"/></div>)}</div>{variant!=='promotion'&&<><Skeleton className="h-20"/>{variant==='settings'&&<Skeleton className="h-36"/>}<div className="flex h-14 items-center justify-end gap-2 border-t"><Skeleton className="h-9 w-20"/><Skeleton className="h-9 w-28"/></div></>}</div>)}
  </div>{variant==='promotion'&&<div className="mt-5 rounded-xl border bg-white"><Rows columns={5} rows={8}/></div>}</Loading>
}
export function DrawerSkeleton({ variant = 'detail' }: {variant?:'detail'|'class'|'subject'|'audit'}) {
  if(variant!=='detail')return <Loading label="Loading record details">{variant==='audit'?<div className="grid gap-4 md:grid-cols-2">{[0,1].map(i=><div key={i} className="space-y-4 rounded-lg border p-4"><Skeleton className="h-5 w-28"/>{[0,1,2,3].map(n=><Skeleton key={n} className="h-4 w-full"/>)}</div>)}</div>:<><div className="mb-5 rounded-xl border p-4"><Skeleton className="mb-4 h-5 w-40"/><div className={`grid gap-4 ${variant==='class'?'sm:grid-cols-2':'sm:grid-cols-3'}`}>{Array.from({length:variant==='class'?6:3},(_,i)=><div key={i} className="space-y-2"><Skeleton className="h-3 w-24"/><Skeleton className="h-5 w-32"/></div>)}</div></div><Skeleton className="mb-3 h-5 w-48"/><div className="rounded-lg border"><Rows columns={variant==='class'?9:3} rows={4}/></div></>}</Loading>

  return <Loading label="Loading record details"><div className="space-y-5"><Skeleton className="h-6 w-48"/><div className="grid gap-4 sm:grid-cols-2">{Array.from({length:6},(_,i)=><div key={i} className="space-y-2"><Skeleton className="h-3 w-20"/><Skeleton className="h-5 w-36"/></div>)}</div><div className="flex justify-end gap-2 border-t pt-5"><Skeleton className="h-9 w-20"/><Skeleton className="h-9 w-24"/></div></div></Loading>
}
export function AttendanceSummarySkeleton() {
 return <Loading label="Loading student attendance"><Skeleton className="mb-4 h-14 w-64"/><Cards/><div className="min-h-[320px] rounded-xl border bg-white p-5"><Skeleton className="mb-5 h-5 w-64"/><div className="flex items-center justify-center gap-6"><Skeleton className="h-44 w-44 rounded-full"/><div className="space-y-4">{[0,1,2,3].map(i=><Skeleton key={i} className="h-4 w-28"/>)}</div></div></div><div className="mt-4 flex gap-2 rounded-xl border bg-white p-4">{[0,1,2,3,4].map(i=><Skeleton key={i} className="h-9 w-28"/>)}</div></Loading>
}
export function ProfilePageSkeleton({ teacher = false, documents = false }: { teacher?: boolean; documents?:boolean }) {
  if(documents&&!teacher)return <Loading label="Loading student documents"><Skeleton className="mb-4 h-4 w-28"/><Header/><Skeleton className="mb-5 h-[104px]"/><Skeleton className="mb-5 h-[54px]"/><StudentDocumentsSkeleton/></Loading>
  return <Loading label={`Loading ${teacher?'teacher':'student'} profile`}><Skeleton className="mb-4 h-4 w-28"/><Header/><div className="mb-5 flex h-[104px] items-center gap-4 rounded-xl border bg-white p-4"><Skeleton className="h-12 w-12 rounded-full"/><div className="space-y-2"><Skeleton className="h-5 w-44"/><Skeleton className="h-4 w-64"/></div></div><div className="mb-5 flex h-[54px] gap-3 rounded-xl border bg-white p-2">{Array.from({length:teacher?4:6},(_,i)=><Skeleton key={i} className="h-9 w-28"/>)}</div><div className="space-y-4">{Array.from({length:teacher?4:5},(_,i)=><div key={i} className="space-y-4 rounded-xl border bg-white p-4"><Skeleton className="h-5 w-40"/><div className="grid gap-4 sm:grid-cols-2">{Array.from({length:i===0?6:4},(_,n)=><div key={n} className="space-y-2"><Skeleton className="h-3 w-24"/><Skeleton className="h-5 w-40"/></div>)}</div></div>)}</div></Loading>
}
export function StudentDocumentsSkeleton(){return <Loading label="Loading generated documents"><div className="mb-5 grid gap-3 sm:grid-cols-3">{[0,1,2].map(i=><div key={i} className="flex min-h-[184px] flex-col rounded-xl border bg-white p-4"><Skeleton className="mb-3 h-[21px] w-[21px]"/><Skeleton className="h-5 w-32"/><div className="mt-2 flex-1 space-y-2"><Skeleton className="h-3 w-full"/><Skeleton className="h-3 w-4/5"/></div><Skeleton className="mt-4 h-8 w-24"/></div>)}</div><div className="mb-4 flex items-center justify-between"><Skeleton className="h-5 w-36"/><Skeleton className="h-9 w-32"/></div><div className="rounded-xl border bg-white"><Toolbar controls={2}/><Rows columns={7} rows={5}/><Footer/></div></Loading>}
export function FeeStructuresSkeleton() {
  return <Loading label="Loading fee structures"><Header/><div className="mb-4 flex items-end gap-3"><Skeleton className="h-14 w-64"/><Skeleton className="h-14 w-48"/></div>{[0,1].map(i=><div key={i} className="mb-4 rounded-xl border bg-white"><div className="flex h-[82px] items-center justify-between bg-indigo-50 p-4"><Skeleton className="h-6 w-40"/><Skeleton className="h-8 w-20"/></div><Rows columns={4} rows={3}/></div>)}</Loading>
}
export function RouteSkeleton({ path, root = false }: { path: string; root?: boolean }) {
  if(path.includes('dashboard')) return <DashboardSkeleton role={root?'ROOT':undefined}/>
  if(path.includes('data-migration'))return <MigrationSkeleton/>
  if(path.includes('audit-logs')) return <TablePageSkeleton variant="audit" columns={root?7:6}/>
  if(path==='/certificates'||path==='/documents') return <TablePageSkeleton variant="certificates" columns={9}/>
  if(path.includes('data-explorer')) return <TablePageSkeleton variant="explorer" columns={6}/>
  if(/^\/students\/[^/]+/.test(path)) return <ProfilePageSkeleton/>
  if(/^\/teachers\/[^/]+/.test(path)) return <ProfilePageSkeleton teacher/>
  if(path==='/admissions') return <TablePageSkeleton variant="admissions" columns={5}/>
  if(path==='/classes') return <TablePageSkeleton variant="classes" columns={6}/>
  if(path==='/subjects') return <TablePageSkeleton variant="subjects" columns={4}/>
  if(path==='/students'||path==='/teachers') return <TablePageSkeleton variant={path==='/students'?'students':'teachers'} columns={path==='/teachers'?6:7}/>
  if(path==='/sessions') return <TablePageSkeleton variant="sessions" columns={6}/>
  if(path==='/events') return <TablePageSkeleton variant="events" columns={5}/>
  if(/fees(?!\/structures)|attendance|timetable/.test(path)) return <RegisterGridSkeleton variant={path.includes('timetable')?'timetable':path.includes('attendance')?'attendance':'fees'}/>
  if(path.includes('fees/structures')) return <FeeStructuresSkeleton/>
  if(/settings|profile|rollover|manage/.test(path)) return <FormSettingsSkeleton variant={path.includes('rollover')?'promotion':path.includes('manage')?'lifecycle':'settings'}/>
  return <TablePageSkeleton columns={path.includes('subjects')?2:5}/>
}

export function SavedReceiptsSkeleton(){return <Loading label="Loading saved receipts"><Skeleton className="mb-2 h-5 w-36"/><Skeleton className="mb-3 h-4 w-full"/><div className="overflow-hidden rounded-xl border bg-white"><Toolbar controls={0}/><Rows columns={4} rows={3}/><Footer/></div></Loading>}
