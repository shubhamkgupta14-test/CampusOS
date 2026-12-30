import { Modal } from '../../components/ui/Modal'
import { TablePageSkeleton, DrawerSkeleton } from '../../components/ui/PageSkeletons'
import { usePermissions } from '../../core/permissions'
import { useEffect, useRef, useState } from 'react'
import { api } from '../../core/apiClient'
import { showToast } from '../../core/Toast'
import { Button } from '../../components/ui/Button'
import { DataTable } from '../../components/ui/DataTable'
import { PrintPreview } from '../../components/ui/PrintPreview'

type Kind = 'ID_CARD' | 'EMPLOYMENT_CERTIFICATE'
type Row = Record<string, unknown> & { id: string; kind: Kind; document_no: string; created_at: string }
type Document = Row & { school_name: string; teacher_name: string; employee_code: string; email: string | null; phone: string | null; designation: string | null; joining_date: string | null; issued_on: string; issued_by: string }
const label = (kind: Kind) => kind === 'ID_CARD' ? 'Teacher ID card' : 'Employment certificate'
export function TeacherDocuments({ teacherId }: { teacherId: string }) {
  const [previewLoading,setPreviewLoading]=useState(false)
  const previewRequest=useRef<AbortController|null>(null)
  useEffect(()=>()=>previewRequest.current?.abort(),[])
  const { canWrite } = usePermissions()
  const [rows, setRows] = useState<Row[]>([]), [loading, setLoading] = useState(true), [busy, setBusy] = useState(false), [document, setDocument] = useState<Document | null>(null), [refresh, setRefresh] = useState(0)
  const requests = useRef<Partial<Record<Kind, string>>>({})
  useEffect(() => { let cancelled = false; setLoading(true); void api<Row[]>(`/school/teachers/${teacherId}/documents`).then((data) => { if (!cancelled) setRows(data) }).catch(() => undefined).finally(() => { if (!cancelled) setLoading(false) }); return () => { cancelled = true } }, [teacherId, refresh])
  async function generate(kind: Kind) {
    if (busy) return
    const request = requests.current[kind] ?? crypto.randomUUID(); requests.current[kind] = request; setBusy(true)
    try { setDocument(await api<Document>(`/school/teachers/${teacherId}/documents`, { method: 'POST', body: JSON.stringify({ kind, request_id: request }) })); delete requests.current[kind]; setRefresh((value) => value + 1); showToast('Teacher document generated.', 'success') } catch { /* Retain request ID for safe retries. */ } finally { setBusy(false) }
  }
  async function open(row: Row) {
    previewRequest.current?.abort(); const controller=new AbortController(); previewRequest.current=controller; setPreviewLoading(true)
    try { const value=await api<Document>(`/school/teachers/${teacherId}/documents/${row.id}`,{signal:controller.signal}); if(!controller.signal.aborted)setDocument(value) } catch { /* Shared API toast; cancellation is silent. */ } finally { if(previewRequest.current===controller)setPreviewLoading(false) }
  }
  return <><Modal open={previewLoading} title="Document preview" onClose={()=>{previewRequest.current?.abort();setPreviewLoading(false)}}><DrawerSkeleton/></Modal><div className="mb-5 grid gap-3 sm:grid-cols-2">{(['ID_CARD', 'EMPLOYMENT_CERTIFICATE'] as const).map((kind) => <section key={kind} className="rounded-xl border bg-white p-4"><h2 className="text-sm font-semibold">{label(kind)}</h2><p className="mb-4 mt-2 text-xs text-slate-500">Generate a saved printable copy from the current teacher record.</p>{canWrite('documents') && <Button size="sm" disabled={busy} onClick={() => void generate(kind)}>Generate</Button>}</section>)}</div><h2 className="mb-3 text-sm font-semibold">Generated documents</h2>{loading ? <TablePageSkeleton header={false} columns={4} rows={4}/> : <DataTable rows={rows} onRowClick={(row) => void open(row)} columns={[{ key: 'document_no', label: 'Document number' }, { key: 'kind', label: 'Document', render: (row) => label(row.kind) }, { key: 'created_at', label: 'Generated', render: (row) => new Date(row.created_at).toLocaleDateString() }]} empty="No teacher documents generated yet." />}
    {document && <PrintPreview title={label(document.kind)} onClose={() => setDocument(null)}><div className="space-y-6"><header className="border-b pb-4 text-center"><h2 className="text-xl font-semibold">{document.school_name}</h2><p className="mt-3 text-sm font-semibold uppercase tracking-wider">{label(document.kind)}</p></header><p className="flex justify-between text-xs text-slate-500"><span>{document.document_no}</span><span>Issued {document.issued_on}</span></p><dl className="grid grid-cols-2 gap-4">{[['Teacher', document.teacher_name], ['Employee ID', document.employee_code], ['Designation', document.designation || 'Not provided'], ['Joining date', document.joining_date || 'Not provided'], ['Email', document.email || '-'], ['Phone', document.phone || '-']].map(([key, value]) => <div key={key}><dt className="text-xs text-slate-500">{key}</dt><dd className="mt-1 text-sm font-medium">{value}</dd></div>)}</dl>{document.kind === 'EMPLOYMENT_CERTIFICATE' && <p className="py-5 text-sm leading-8">This is to certify that <strong>{document.teacher_name}</strong>, employee ID <strong>{document.employee_code}</strong>, is recorded as a member of the teaching staff of <strong>{document.school_name}</strong>{document.joining_date ? `, with joining date ${document.joining_date}` : ''}.</p>}<footer className="flex justify-between gap-5 border-t pt-5 text-xs text-slate-500"><span>Prepared by {document.issued_by}</span><span>Authorised signatory / School seal</span></footer></div></PrintPreview>}
  </>
}
