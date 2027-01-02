import { FieldLabel } from '../../components/ui/FieldLabel'
import {useEffect,useState,type FormEvent} from 'react'
import {api} from '../../core/apiClient'
import {Modal} from '../../components/ui/Modal'
import {Dropdown} from '../../components/ui/Dropdown'
import {Button} from '../../components/ui/Button'
import {DrawerSkeleton} from '../../components/ui/PageSkeletons'
import {showToast} from '../../core/Toast'
type Option={id:string;name:string}
export function QuickClassAssignment({classId,sectionId,kind,currentTeacher,onClose,onSaved}:{classId:string;sectionId?:string;kind:'teacher'|'monitor';currentTeacher:string;onClose:()=>void;onSaved:()=>void}){
 const [options,setOptions]=useState<Option[]>([]),[recipient,setRecipient]=useState(kind==='teacher'?currentTeacher:''),[loading,setLoading]=useState(true),[busy,setBusy]=useState(false)
 useEffect(()=>{const controller=new AbortController();void api<{teachers:Option[];students:Option[]}>(`/school/setup/classes/${classId}/assignment-options${sectionId?`?section_id=${sectionId}`:''}`,{signal:controller.signal}).then(data=>setOptions(kind==='teacher'?data.teachers:data.students)).catch(()=>undefined).finally(()=>{if(!controller.signal.aborted)setLoading(false)});return()=>controller.abort()},[classId,sectionId,kind])
 async function save(event:FormEvent){event.preventDefault();if(busy)return;setBusy(true);try{await api(`/school/setup/classes/${classId}/quick-assignment`,{method:'PUT',body:JSON.stringify({section_id:sectionId||null,kind,recipient_id:recipient||null})});showToast('Class assignment updated.','success');onSaved()}catch{/* Shared toast */}finally{setBusy(false)}}
 return <Modal open size="md" title={kind==='teacher'?'Assign class teacher':'Assign class monitor'} onClose={()=>{if(!busy)onClose()}}>{loading?<DrawerSkeleton/>:<form onSubmit={e=>void save(e)}><FieldLabel className="block text-xs text-slate-600">{kind==='teacher'?'Eligible teacher':'Student in active session'}<Dropdown searchable className="mt-1 h-10 border" value={recipient} onChange={e=>setRecipient(e.target.value)}><option value="">Not assigned</option>{options.map(option=><option key={option.id} value={option.id}>{option.name}</option>)}</Dropdown></FieldLabel><p className="mt-3 text-xs text-slate-500">{kind==='teacher'?'First-period lessons are updated only when the teacher is qualified and available.':'Only active students in this class-section can be assigned.'}</p><div className="mt-5 flex justify-end gap-2"><Button type="button" variant="secondary" onClick={onClose}>Cancel</Button><Button disabled={busy}>Save assignment</Button></div></form>}</Modal>
}
