import type { LucideIcon } from 'lucide-react'
export const statTones = ['border-blue-100 bg-blue-50 text-blue-800', 'border-violet-100 bg-violet-50 text-violet-800', 'border-emerald-100 bg-emerald-50 text-emerald-800', 'border-amber-100 bg-amber-50 text-amber-800', 'border-cyan-100 bg-cyan-50 text-cyan-800', 'border-rose-100 bg-rose-50 text-rose-800']
export function StatCard({ label, value, icon: Icon, tone = 0 }: { label: string; value: string | number; icon: LucideIcon; tone?: number }) {
  return <div className={`h-full min-w-0 rounded-xl border p-3 sm:p-4 shadow-sm ${statTones[tone % statTones.length]}`}><div className="flex items-center justify-between gap-2 sm:gap-3"><p className="text-xs font-medium opacity-80">{label}</p><span className="rounded-lg bg-white/70 p-2"><Icon size={18} /></span></div><p className="mt-2 break-words text-lg font-semibold sm:text-xl tabular-nums">{value}</p></div>
}
