import { useEffect,useRef,useState } from 'react'
import { Eye,Printer } from 'lucide-react'
import { api } from '../../core/apiClient'
import { DataTable } from '../../components/ui/DataTable'
import { SavedReceiptsSkeleton } from '../../components/ui/PageSkeletons'
import type { Certificate,CertificateRow } from './types'
export function SavedReceiptChooser({studentId,sessionId,onPreview}:{studentId:string;sessionId:string;onPreview:(value:Certificate,print:boolean)=>void}){
 const [rows,setRows]=useState<CertificateRow[]>([]),[loading,setLoading]=useState(true),[opening,setOpening]=useState(false)
 const request=useRef<AbortController|null>(null)
 useEffect(()=>()=>request.current?.abort(),[])
 useEffect(()=>{request.current?.abort();setOpening(false);const controller=new AbortController();setRows([]);setLoading(true);if(!studentId){setLoading(false);return}const params=new URLSearchParams({student_id:studentId,certificate_type:'FEE_RECEIPT',...(sessionId?{academic_session_id:sessionId}:{})});void api<CertificateRow[]>(`/school/certificates?${params}`,{signal:controller.signal}).then(value=>{if(!controller.signal.aborted)setRows(value)}).catch(()=>undefined).finally(()=>{if(!controller.signal.aborted)setLoading(false)});return()=>controller.abort()},[studentId,sessionId])
 async function open(row:CertificateRow,print=false){if(opening)return;request.current?.abort();const controller=new AbortController();request.current=controller;setOpening(true);try{const value=await api<Certificate>(`/school/certificates/${row.id}`,{signal:controller.signal});if(!controller.signal.aborted)onPreview(value,print)}catch{/* Shared API toast. */}finally{if(!controller.signal.aborted)setOpening(false)}}
 if(!studentId)return <p className="text-xs text-slate-500">Select a student to view their saved receipts.</p>
 if(loading)return <SavedReceiptsSkeleton/>
 return <section><h3 className="mb-2 text-sm font-semibold">Saved fee receipts</h3><p className="mb-3 text-xs text-slate-500">Payment receipts are created automatically when fees are collected. View or print the saved payment proof below.</p><DataTable rows={rows} filtersEnabled={false} columns={[{key:'certificate_no',label:'Receipt number'},{key:'details',label:'Details',value:r=>r.details||r.purpose||'-',render:r=>r.details||r.purpose||'-'},{key:'issued_at',label:'Paid on',render:r=>new Date(r.issued_at).toLocaleDateString()},{key:'actions',label:'Actions',sortable:false,value:()=>'',render:r=><div className="flex gap-1" onClick={event=>event.stopPropagation()}><button type="button" aria-label="View receipt" title="View receipt" disabled={opening} className="rounded-lg p-2 text-[var(--color-primary)] hover:bg-slate-100" onClick={()=>void open(r)}><Eye size={16}/></button><button type="button" aria-label="Print receipt" title="Print receipt" disabled={opening} className="rounded-lg p-2 text-slate-600 hover:bg-slate-100" onClick={()=>void open(r,true)}><Printer size={16}/></button></div>}]} onRowClick={r=>void open(r)} empty="No fee receipts in this session. Collect a payment to create one."/></section>
}
