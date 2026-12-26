import { useCallback, useEffect, useState } from 'react'
import { api } from '../../core/apiClient'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Modal } from '../../components/ui/Modal'
import { PageHeader } from '../../components/ui/PageHeader'
import type { SchoolRecord } from './types'

export function SchoolLifecyclePage() {
  const [schools, setSchools] = useState<SchoolRecord[]>([]); const [code, setCode] = useState(''); const [confirm, setConfirm] = useState(false); const [allConfirm, setAllConfirm] = useState(false); const [typed, setTyped] = useState(''); const school = schools.find((item) => item.school_code === code)
  const load = useCallback(async () => { const data = await api<{ items: SchoolRecord[] }>('/root/schools'); setSchools(data.items); }, [])
  useEffect(() => { void load() }, [load])
  async function toggle() { if (!school) return; await api(`/root/schools/${school.school_code}/status`, { method: 'PATCH', body: JSON.stringify({ status: school.status === 'ACTIVE' ? 'DISABLED' : 'ACTIVE' }) }); await load() }
  async function removeAll() { await api('/root/schools', { method: 'DELETE', body: JSON.stringify({ confirmation_code: 'DELETE ALL SCHOOLS' }) }); setAllConfirm(false); setTyped(''); setCode(''); await load() } async function remove() { if (!school) return; await api(`/root/schools/${school.school_code}`, { method: 'DELETE', body: JSON.stringify({ confirmation_code: typed }) }); setConfirm(false); setTyped(''); setCode(''); await load() }
  return <><PageHeader title="School lifecycle" description="Disable, reactivate, or permanently delete a tenant" /><div className="max-w-2xl space-y-4"><section className="rounded-xl border bg-white p-5"><label className="text-xs font-medium text-slate-600">School<select value={code} onChange={(e) => setCode(e.target.value)} className="mt-1 h-9 w-full rounded-lg border px-3 text-sm"><option value="">Select a school</option>{schools.map((item) => <option key={item.id} value={item.school_code}>{item.school_code} ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â {item.name}</option>)}</select></label>{school && <div className="mt-4 flex items-center justify-between border-t pt-4"><div><p className="text-sm font-medium">Access status</p><Badge tone={school.status === 'ACTIVE' ? 'success' : 'danger'}>{school.status}</Badge></div><Button variant={school.status === 'ACTIVE' ? 'danger' : 'primary'} onClick={toggle}>{school.status === 'ACTIVE' ? 'Disable school' : 'Reactivate school'}</Button></div>}</section><section className="rounded-xl border border-red-200 bg-white p-5"><h2 className="text-base font-semibold text-red-700">Delete school</h2><p className="mt-1 text-sm text-slate-500">Permanently removes this school and every tenant-owned record. The Root account is never affected.</p><div className="mt-4 flex flex-wrap gap-2"><Button variant="danger" disabled={!school} onClick={() => setConfirm(true)}>Delete selected school</Button><Button variant="danger" onClick={() => { setTyped(''); setAllConfirm(true) }}>Delete all schools</Button></div></section></div><Modal open={confirm} title="Confirm school deletion" size="sm" onClose={() => setConfirm(false)}><p className="text-sm text-slate-600">Type <strong>{school?.school_code}</strong> to permanently delete this tenant.</p><Input className="mt-4" value={typed} onChange={(e) => setTyped(e.target.value)} /><div className="mt-5 flex justify-end gap-2"><Button variant="secondary" onClick={() => setConfirm(false)}>Cancel</Button><Button variant="danger" disabled={typed !== school?.school_code} onClick={remove}>Delete permanently</Button></div></Modal><Modal open={allConfirm} title="Delete all schools" size="sm" onClose={() => setAllConfirm(false)}><p className="text-sm text-slate-600">This permanently deletes every school and all tenant data. Type <strong>DELETE ALL SCHOOLS</strong> to continue.</p><Input className="mt-4" value={typed} onChange={(e) => setTyped(e.target.value)} /><div className="mt-5 flex justify-end gap-2"><Button variant="secondary" onClick={() => setAllConfirm(false)}>Cancel</Button><Button variant="danger" disabled={typed !== 'DELETE ALL SCHOOLS'} onClick={removeAll}>Delete all</Button></div></Modal></>
}






