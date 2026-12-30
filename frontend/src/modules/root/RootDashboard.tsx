import { DashboardSkeleton } from '../../components/ui/PageSkeletons'
import { School, CircleCheck, Ban, Layers } from 'lucide-react'
import { StatCard } from '../../components/ui/StatCard'
import { loadSchools } from './schoolList'
import { useEffect, useState } from 'react'
import { Badge } from '../../components/ui/Badge'
import { DataTable } from '../../components/ui/DataTable'
import { PageHeader } from '../../components/ui/PageHeader'
import type { SchoolRecord } from './types'

export function RootDashboard() {
  const [loading,setLoading] = useState(true)
  const [schools, setSchools] = useState<SchoolRecord[]>([])
  useEffect(() => { void loadSchools().then(setSchools).catch(() => undefined).finally(() => setLoading(false)) }, [])
  const active = schools.filter((item) => item.status === 'ACTIVE').length
  const cards = [['Total schools', schools.length], ['Active', active], ['Disabled', schools.length - active], ['Basic bundle', schools.filter((item) => item.bundle_code === 'BASIC').length]]
  if (loading) return <DashboardSkeleton role="ROOT" />
  return <><PageHeader title="Root dashboard" description="Platform tenant overview" /><div className="mb-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">{cards.map(([label, value], index) => <StatCard key={label} label={String(label)} value={value} icon={[School, CircleCheck, Ban, Layers][index]} tone={index} />)}</div><h2 className="mb-3 text-sm font-medium">Recent schools</h2><DataTable rows={schools} columns={[{ key: 'school_code', label: 'School ID' }, { key: 'name', label: 'Name' }, { key: 'bundle_code', label: 'Bundle' }, { key: 'status', label: 'Status', render: (row) => <Badge tone={row.status === 'ACTIVE' ? 'success' : 'danger'}>{row.status}</Badge> }]} /></>
}
