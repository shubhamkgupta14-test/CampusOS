import { useEffect, useState } from 'react'
import { api } from '../../core/apiClient'
import { Badge, ClassBadge } from '../../components/ui/Badge'
import { DataTable } from '../../components/ui/DataTable'
import { DrawerSkeleton } from '../../components/ui/PageSkeletons'
type Details={category?:string;code:string;teacher_count:number;teachers:Array<Record<string,unknown>&{id:string;name:string;classes:string[]}>}
export function SubjectDetails({id}:{id:string}){
 const [data,setData]=useState<Details|null>(null),[failed,setFailed]=useState(false)
 useEffect(()=>{const controller=new AbortController();setData(null);setFailed(false);void api<Details>(`/school/setup/subjects/${id}/details`,{signal:controller.signal}).then(setData).catch(()=>{if(!controller.signal.aborted)setFailed(true)});return()=>controller.abort()},[id])
 if(!data)return failed?<p className="text-sm text-slate-500">Subject details could not be loaded.</p>:<DrawerSkeleton variant="subject"/>
 return <div className="space-y-5"><section className="rounded-xl border p-4"><h3 className="mb-4 text-sm font-semibold">Subject information</h3><dl className="grid grid-cols-1 gap-4 sm:grid-cols-3"><div><dt className="text-xs text-slate-500">Code</dt><dd className="mt-1"><Badge>{data.code}</Badge></dd></div><div><dt className="text-xs text-slate-500">Teacher count</dt><dd className="mt-1 text-sm">{data.teacher_count}</dd></div><div><dt className="text-xs text-slate-500">Category</dt><dd className="mt-1"><Badge>{data.category??'CORE'}</Badge></dd></div></dl></section><section><h3 className="mb-3 text-sm font-semibold">Teachers</h3><DataTable rows={data.teachers} toolbar={false} searchable={false} filtersEnabled={false} paginationEnabled={false} columns={[{key:'id',label:'Teacher ID'},{key:'name',label:'Name'},{key:'classes',label:'Assigned class',render:row=><div className="flex flex-wrap gap-1">{row.classes.length?row.classes.map((value,i)=><span key={value}>{i>0&&', '}<ClassBadge>{value}</ClassBadge></span>):'-'}</div>}]}/></section></div>
}
