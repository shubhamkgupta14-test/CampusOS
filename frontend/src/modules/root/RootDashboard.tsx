import { useEffect, useState } from 'react'
import { api } from '../../core/apiClient'
import { Badge } from '../../components/ui/Badge'
import { DataTable } from '../../components/ui/DataTable'
import { PageHeader } from '../../components/ui/PageHeader'
import type { SchoolRecord } from './types'

export function RootDashboard() {
  const [schools, setSchools] = useState<SchoolRecord[]>([])
  useEffect(() => { void api<{ items: SchoolRecord[] }>('/root/schools?limit=5').then((data) => setSchools(data.items)) }, [])
  const active = schools.filter((item) => item.status === 'ACTIVE').length
  const cards = [['Total schools', schools.length], ['Active', active], ['Disabled', schools.length - active], ['Basic bundle', schools.filter((item) => item.bundle_code === 'BASIC').length]]
  return <><PageHeader title="Root dashboard" description="Platform tenant overview" /><div className="mb-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{cards.map(([label, value]) => <div key={label} className="rounded-xl border bg-white p-4 shadow-sm"><p className="text-xs font-medium text-slate-500">{label}</p><p className="mt-2 text-xl font-semibold">{value}</p></div>)}</div><h2 className="mb-3 text-sm font-medium">Recent schools</h2><DataTable rows={schools} columns={[{ key: 'school_code', label: 'School ID' }, { key: 'name', label: 'Name' }, { key: 'bundle_code', label: 'Bundle' }, { key: 'status', label: 'Status', render: (row) => <Badge tone={row.status === 'ACTIVE' ? 'success' : 'danger'}>{row.status}</Badge> }]} /></>
}
