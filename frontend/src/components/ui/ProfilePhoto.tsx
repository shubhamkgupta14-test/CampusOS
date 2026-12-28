import { Camera } from 'lucide-react'
import { Button } from './Button'

export function ProfilePhoto({ name }: { name: string }) {
  return <section className="flex flex-wrap items-center gap-4 rounded-xl border bg-white p-4"><div className="relative flex h-20 w-20 shrink-0 items-center justify-center rounded-full border-2 border-dashed border-slate-200 bg-slate-50 text-xl font-semibold text-slate-400">{name.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join('') || <Camera size={24} />}<Camera size={16} className="absolute bottom-0 right-0 rounded-full bg-white p-0.5" /></div><div><h2 className="text-sm font-semibold">Profile photo</h2><p className="mb-3 mt-1 text-xs text-slate-500">Photo upload will be available in a future update.</p><Button type="button" size="sm" variant="secondary" disabled>Upload photo</Button></div></section>
}
