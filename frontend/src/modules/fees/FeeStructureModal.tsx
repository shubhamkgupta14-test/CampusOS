import { FieldLabel } from '../../components/ui/FieldLabel'
import { Dropdown } from '../../components/ui/Dropdown'
import { DrawerSkeleton } from '../../components/ui/PageSkeletons'
import { useEffect, useState } from 'react'
import { Printer } from 'lucide-react'
import { api } from '../../core/apiClient'
import { Modal } from '../../components/ui/Modal'
import { Button } from '../../components/ui/Button'
import { amount, currency } from './money'
import { structureSummary } from './structureSummary'
import type { Component } from './types'

type Session = { id: string; name: string; is_active?: boolean; start_date?: string; end_date?: string }
type ClassOption = { id: string; name: string }
type School = { name: string; school_code: string }

function formattedDate(value: string) {
  return new Date(`${value}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
}

export function FeeStructureModal({ sessions, classes, sessionId, initialClassId = '', onClose }: { sessions: Session[]; classes: ClassOption[]; sessionId?: string; initialClassId?: string; onClose: () => void }) {
  const active = sessionId ? sessions.find(session => session.id === sessionId) : sessions.find((s) => s.is_active && (s.end_date ?? '') >= new Date().toLocaleDateString('en-CA'))
  const [classId, setClassId] = useState(initialClassId)
  const [components, setComponents] = useState<Component[]>([])
  const [school, setSchool] = useState<School | null>(null)
  const [loading, setLoading] = useState(!!active)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    if (!active) return
    let cancelled = false
    setLoading(true)
    void Promise.all([
      api<Component[]>(`/school/fees/components?academic_session_id=${active.id}`),
      api<School>('/school/branding'),
    ]).then(([fees, details]) => {
      if (!cancelled) { setComponents(fees); setSchool(details); setFailed(false) }
    }).catch(() => { if (!cancelled) setFailed(true) }).finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [active?.id]) // eslint-disable-line react-hooks/exhaustive-deps

  const selected = classes.find((c) => c.id === classId)
  const fees = components.filter((c) => c.class_id === classId && c.academic_session_id === active?.id)
  const summary = structureSummary(fees, active?.start_date ?? '', active?.end_date ?? '')
  const printable = !!school && !!active && !!selected && fees.length > 0 && summary.monthKeys.length > 0 && !loading && !failed

  return <Modal open title="Fees structure" size="lg" onClose={onClose}>
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 print:hidden">
      <FieldLabel className="text-xs font-medium text-slate-600">{sessionId ? 'Academic session' : 'Active session'}
        <Dropdown disabled value={active?.id ?? ''} className="mt-1 h-9 w-full rounded-lg border bg-slate-50 px-3 text-sm">
          <option value={active?.id ?? ''}>{active?.name ?? 'No active session'}</option>
        </Dropdown>
      </FieldLabel>
      <FieldLabel className="text-xs font-medium text-slate-600">Class
        <Dropdown aria-label="Fee structure class" value={classId} onChange={(e) => setClassId(e.target.value)} disabled={!active || loading} className="mt-1 h-9 w-full rounded-lg border bg-white px-3 text-sm">
          <option value="">Select class</option>
          {[...classes].sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true })).map((c) => <option key={c.id} value={c.id}>Class {c.name}</option>)}
        </Dropdown>
      </FieldLabel>
    </div>
    {!active && <p className="mt-5 text-sm text-slate-500">Activate an academic session to view its fee structure.</p>}
    {loading && <DrawerSkeleton />}
    {failed && <p className="mt-5 text-sm text-slate-500">Unable to load the fee structure. Close this modal and retry.</p>}
    {active && !loading && !failed && !classId && <p className="mt-5 text-sm text-slate-500">Select a class to preview its printable fee structure.</p>}
    {active && selected && !loading && !failed && !fees.length && <p className="mt-5 text-sm text-slate-500">No fees are configured for Class {selected.name} in {active.name}.</p>}
    {printable && <article className="fee-document-print mt-5 rounded-lg border border-slate-200 bg-white p-5 text-slate-900">
      <header className="border-b border-slate-200 pb-4 text-center">
        <h2 className="text-xl font-semibold">{school.name}</h2>
        <p className="mt-1 text-xs text-slate-500">School ID: {school.school_code}</p>
        <h3 className="mt-4 text-sm font-semibold uppercase tracking-wider">Fee structure · Academic session {active.name}</h3>
      </header>
      <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
        <div><dt className="text-xs text-slate-500">Class</dt><dd className="mt-1 font-medium">Class {selected.name} · All sections</dd></div>
        <div><dt className="text-xs text-slate-500">Session period</dt><dd className="mt-1">{formattedDate(active.start_date!)} – {formattedDate(active.end_date!)}</dd></div>
      </dl>
      <table className="mt-5 w-full text-left text-sm">
        <thead className="border-y border-slate-200 bg-slate-50 text-xs text-slate-500"><tr><th className="px-2 py-2">Fee component</th><th className="px-2 py-2">Frequency</th><th className="px-2 py-2 text-right">Rate</th><th className="px-2 py-2 text-right">Session total</th></tr></thead>
        <tbody>
          {summary.monthly && <tr className="border-b border-slate-100"><td className="px-2 py-3 font-medium">{summary.monthly.name}</td><td className="px-2 py-3">Monthly × {summary.monthKeys.length}</td><td className="px-2 py-3 text-right tabular-nums">{currency(summary.monthly.amount)}</td><td className="px-2 py-3 text-right tabular-nums">{currency(amount(summary.monthlyTotal))}</td></tr>}
          {summary.other.map((fee) => <tr key={fee.id} className="border-b border-slate-100"><td className="px-2 py-3">{fee.name}</td><td className="px-2 py-3">Once per session</td><td className="px-2 py-3 text-right tabular-nums">{currency(fee.amount)}</td><td className="px-2 py-3 text-right tabular-nums">{currency(fee.amount)}</td></tr>)}
        </tbody>
        <tfoot><tr className="border-t-2 border-slate-300"><th colSpan={3} className="px-2 py-3 text-left">Total session fees</th><td className="px-2 py-3 text-right font-semibold tabular-nums">{currency(amount(summary.total))}</td></tr></tfoot>
      </table>
      {summary.monthly && <section className="mt-5"><h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Monthly tuition schedule</h4><div className="mt-3 grid grid-cols-3 gap-2 sm:grid-cols-4">{summary.monthKeys.map((key) => <div key={key} className="rounded border border-slate-200 px-2 py-2 text-xs"><p className="text-slate-500">{new Date(`${key}-01T00:00:00`).toLocaleDateString('en-IN', { month: 'short', year: 'numeric' })}</p><p className="mt-1 font-medium tabular-nums">{currency(amount(summary.monthlyRate))}</p></div>)}</div></section>}
      <footer className="mt-5 border-t border-slate-200 pt-3 text-xs text-slate-500"><p>All amounts are in INR. Monthly tuition applies to each session month; Other fees are charged once per session.</p><p className="mt-1">Issued on {new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })}</p></footer>
    </article>}
    <div className="mt-5 flex justify-end gap-2 print:hidden"><Button variant="secondary" onClick={onClose}>Close</Button><Button disabled={!printable} onClick={() => window.print()}><Printer size={16} className="mr-2" />Print / Save PDF</Button></div>
  </Modal>
}
