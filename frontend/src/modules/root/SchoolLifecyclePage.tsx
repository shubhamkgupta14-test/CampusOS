import { FieldLabel } from '../../components/ui/FieldLabel'
import { Dropdown } from '../../components/ui/Dropdown'
import { FormSettingsSkeleton } from '../../components/ui/PageSkeletons'
import { FilterPanel } from '../../components/ui/FilterPanel'
import { loadSchools } from './schoolList'
import { useCallback, useEffect, useState } from 'react'
import { api } from '../../core/apiClient'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Modal } from '../../components/ui/Modal'
import { PageHeader } from '../../components/ui/PageHeader'
import type { SchoolRecord } from './types'

export function SchoolLifecyclePage() {
 const [pageLoading,setPageLoading] = useState(true)
  const [search, setSearch] = useState(''); const [status, setStatus] = useState('')
  const [schools, setSchools] = useState<SchoolRecord[]>([]); const [code, setCode] = useState(''); const [dropdownOpen, setDropdownOpen] = useState(false); const [confirm, setConfirm] = useState(false); const [allConfirm, setAllConfirm] = useState(false); const [typed, setTyped] = useState(''); const school = schools.find((item) => item.school_code === code)
  const load = useCallback(async () => { setSchools(await loadSchools()); }, [])
  useEffect(() => { void load().catch(() => undefined).finally(() => setPageLoading(false)) }, [load])
  async function toggle() { if (!school) return; await api(`/root/schools/${school.school_code}/status`, { method: 'PATCH', body: JSON.stringify({ status: school.status === 'ACTIVE' ? 'DISABLED' : 'ACTIVE' }) }); await load() }
  async function removeAll() { await api('/root/schools', { method: 'DELETE', body: JSON.stringify({ confirmation_code: 'DELETE ALL SCHOOLS' }) }); setAllConfirm(false); setTyped(''); setCode(''); await load() } async function remove() { if (!school) return; await api(`/root/schools/${school.school_code}`, { method: 'DELETE', body: JSON.stringify({ confirmation_code: typed }) }); setConfirm(false); setTyped(''); setCode(''); await load() }
  const filtered = schools.filter((item) => `${item.school_code} ${item.name} ${item.admin_email ?? ''}`.toLowerCase().includes(search.trim().toLowerCase()) && (!status || item.status === status)).sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }))

 if (pageLoading) return <FormSettingsSkeleton variant="lifecycle" />
  return <><PageHeader title="School lifecycle" description="Disable, reactivate, or permanently delete a tenant" /><div className="max-w-2xl space-y-4"><div className="flex flex-wrap gap-3"><Input aria-label="Search schools" placeholder="Search school name, ID or admin email" value={search} onChange={(event) => setSearch(event.target.value)} /><FilterPanel active={status ? 1 : 0} onClear={() => { setStatus('') }}><Dropdown aria-label="Filter schools by status" value={status} onChange={(event) => setStatus(event.target.value)} className="h-9 rounded-lg border bg-white px-3 text-sm"><option value="">All statuses</option><option value="ACTIVE">Active</option><option value="DISABLED">Disabled</option></Dropdown></FilterPanel><Button variant="ghost" onClick={() => { setSearch(''); setStatus('') }}>Clear</Button></div><section className="rounded-xl border bg-white p-5"><FieldLabel className="text-xs font-medium text-slate-600">School<div className="relative mt-1"><button type="button" onClick={() => setDropdownOpen(!dropdownOpen)} className="flex h-12 w-full items-center justify-between rounded-lg border border-slate-300 bg-white px-4 text-left text-base text-slate-700"><span>{school ? `${school.school_code} - ${school.name}` : 'Select a school'}</span><span className="text-slate-500">⌄</span></button>{dropdownOpen && <div className="absolute z-20 mt-1 w-full overflow-hidden rounded-lg border border-slate-200 bg-white py-1 shadow-lg">{filtered.length === 0 ? <p className="px-4 py-3 text-sm text-slate-500">No schools found</p> : <><button type="button" onClick={() => { setCode(''); setDropdownOpen(false) }} className="block w-full px-4 py-2 text-left text-sm text-slate-700 hover:bg-slate-50">Select a school</button>{filtered.map((item) => <button type="button" key={item.id} onClick={() => { setCode(item.school_code); setDropdownOpen(false) }} className="block w-full px-4 py-2 text-left text-sm text-slate-700 hover:bg-slate-50">{item.school_code} - {item.name}</button>)}</>}</div>}</div></FieldLabel>{school && <div className="mt-4 flex items-center justify-between border-t pt-4"><div><p className="text-sm font-medium">Access status</p><Badge tone={school.status === 'ACTIVE' ? 'success' : 'danger'}>{school.status}</Badge></div><Button variant={school.status === 'ACTIVE' ? 'danger' : 'primary'} onClick={() => void toggle().catch(() => undefined)}>{school.status === 'ACTIVE' ? 'Disable school' : 'Reactivate school'}</Button></div>}</section><section className="rounded-xl border border-red-200 bg-white p-5"><h2 className="text-base font-semibold text-red-700">Delete school</h2><p className="mt-1 text-sm text-slate-500">Permanently removes this school and every tenant-owned record. The Root account is never affected.</p><div className="mt-4 flex flex-wrap gap-2"><Button variant="danger" disabled={!school} onClick={() => setConfirm(true)}>Delete selected school</Button><Button variant="danger" onClick={() => { setTyped(''); setAllConfirm(true) }}>Delete all schools</Button></div></section></div><Modal open={confirm} title="Confirm school deletion" size="sm" onClose={() => setConfirm(false)}><p className="text-sm text-slate-600">Type <strong>{school?.school_code}</strong> to permanently delete this tenant.</p><Input className="mt-4" value={typed} onChange={(e) => setTyped(e.target.value)} /><div className="mt-5 flex justify-end gap-2"><Button variant="secondary" onClick={() => setConfirm(false)}>Cancel</Button><Button variant="danger" disabled={typed !== school?.school_code} onClick={() => void remove().catch(() => undefined)}>Delete permanently</Button></div></Modal><Modal open={allConfirm} title="Delete all schools" size="sm" onClose={() => setAllConfirm(false)}><p className="text-sm text-slate-600">This permanently deletes every school and all tenant data. Type <strong>DELETE ALL SCHOOLS</strong> to continue.</p><Input className="mt-4" value={typed} onChange={(e) => setTyped(e.target.value)} /><div className="mt-5 flex justify-end gap-2"><Button variant="secondary" onClick={() => setAllConfirm(false)}>Cancel</Button><Button variant="danger" disabled={typed !== 'DELETE ALL SCHOOLS'} onClick={() => void removeAll().catch(() => undefined)}>Delete all</Button></div></Modal></>
}








