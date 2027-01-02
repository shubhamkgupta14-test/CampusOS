import { TablePageSkeleton } from '../../components/ui/PageSkeletons'
import { usePermissions } from '../../core/permissions'
import { useEffect, useState } from 'react'
import { api } from '../../core/apiClient'
import { DataTable } from '../../components/ui/DataTable'
import { Button } from '../../components/ui/Button'
import { CollectFees } from '../fees/CollectFees'
import { FeeReceipt } from '../fees/FeeReceipt'
import { currency } from '../fees/money'
import type { Receipt, StudentFees as Fees } from '../fees/types'

export function StudentFees({ studentId, admissionNo, activeSession }: { studentId: string; admissionNo: string; activeSession: string }) {
  const { canWrite } = usePermissions()
  const [data, setData] = useState<Fees | null>(null)
  const [loading, setLoading] = useState(true)
  const [collect, setCollect] = useState<string | null>(null)
  const [receipt, setReceipt] = useState<Receipt | null>(null)
  const [refresh, setRefresh] = useState(0)
  useEffect(() => {
    let cancelled = false
    setLoading(true)
    void api<Fees>(`/school/fees/students/${studentId}`).then((value) => { if (!cancelled) setData(value) }).catch(() => undefined).finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [studentId, refresh])
  async function viewReceipt(id: string) { try { setReceipt(await api<Receipt>(`/school/fees/receipts/${id}`)) } catch { /* API toast. */ } }
  if (loading) return <TablePageSkeleton header={false} columns={6} rows={3} />
  if (!data) return <p className="rounded-xl border bg-white p-5 text-sm text-slate-500">Fee history is unavailable. Check that Basic Fees is enabled for this school.</p>
  return <div className="space-y-5"><section><div className="mb-3 flex items-center justify-between"><h2 className="text-sm font-semibold">All-session fee history</h2>{canWrite('fee_collection') && <Button onClick={() => setCollect('')}>Collect fees</Button>}</div><DataTable rows={data.history} searchable={false} filtersEnabled={false} onRowClick={canWrite('fee_collection') ? (row) => setCollect(row.enrollment_id) : undefined} columns={[{ key: 'session_name', label: 'Session' }, { key: 'class_name', label: 'Class / Section', render: (row) => `${row.class_name} / ${row.section_name}` }, { key: 'session_fees', label: 'Session fees', value: (row) => Number(row.session_fees), render: (row) => currency(row.session_fees) }, {key:'opening_balance',label:'Opening balance',value:row=>Number(row.opening_balance??'0'),render:row=>currency(row.opening_balance??'0')}, { key: 'total_collected', label: 'Collected', value: (row) => Number(row.total_collected), render: (row) => <span className="tabular-nums text-emerald-700">{currency(row.total_collected)}</span> }, { key: 'session_due', label: 'Outstanding', value: (row) => Number(row.enrollment_due??row.session_due), render: (row) => <span className="tabular-nums text-rose-700">{currency(row.enrollment_due??row.session_due)}</span> }]} /></section><section><h2 className="mb-3 text-sm font-semibold">Payment receipts</h2><DataTable rows={data.payments} onRowClick={(row) => void viewReceipt(row.id)} columns={[{ key: 'receipt_no', label: 'Receipt' }, { key: 'session_name', label: 'Session' }, { key: 'paid_at', label: 'Paid on', render: (row) => new Date(row.paid_at).toLocaleString() }, { key: 'amount', label: 'Amount', value: (row) => Number(row.amount), render: (row) => currency(row.amount) }]} empty="No payments recorded." /></section>{collect !== null && <CollectFees initialId={admissionNo} initialEnrollment={collect} activeSession={activeSession} onClose={() => setCollect(null)} onSaved={() => setRefresh((value) => value + 1)} onReceipt={setReceipt} />}<FeeReceipt receipt={receipt} onClose={() => setReceipt(null)} /></div>
}
