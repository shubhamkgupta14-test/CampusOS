import { CheckCircle2, Circle } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api } from '../../core/apiClient'
import { PageHeader } from '../../components/ui/PageHeader'

export function DashboardPage() {
  const [counts, setCounts] = useState([0, 0, 0, 0])
  useEffect(() => { void Promise.all(['sessions', 'classes', 'sections', 'subjects'].map((path) => api<Record<string, unknown>[]>(`/school/setup/${path}`))).then((sets) => setCounts([sets[0].filter((item) => item.is_active).length, sets[1].length, sets[2].length, sets[3].length])) }, [])
  const steps = [['Create and activate an academic session', '/sessions'], ['Create classes', '/classes'], ['Add sections', '/sections'], ['Add subjects', '/subjects']]
  let unlocked = true
  return <><PageHeader title="Dashboard" description="Complete school setup in sequence" /><section className="max-w-3xl rounded-xl border bg-white p-5"><h2 className="text-base font-semibold">Setup checklist</h2><p className="mt-1 text-sm text-slate-500">The next step unlocks when the previous one is complete.</p><div className="mt-4 divide-y">{steps.map(([label, href], index) => { const done = counts[index] > 0; const enabled = unlocked; if (!done) unlocked = false; return <a key={href} href={enabled ? href : undefined} className={`flex items-center gap-3 py-3 text-sm ${enabled ? 'text-slate-800' : 'pointer-events-none text-slate-400'}`}>{done ? <CheckCircle2 size={18} className="text-emerald-600" /> : <Circle size={18} />}<span className="flex-1">{index + 1}. {label}</span><span className="text-xs">{done ? 'Complete' : enabled ? 'Continue →' : 'Locked'}</span></a> })}</div></section></>
}
