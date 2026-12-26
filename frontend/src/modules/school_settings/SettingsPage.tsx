import { useEffect, useState, type FormEvent } from 'react'
import { api } from '../../core/apiClient'
import { type ThemeKey, useTheme } from '../../core/ThemeProvider'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { PageHeader } from '../../components/ui/PageHeader'
import { ThemePicker } from '../../components/ui/ThemePicker'

type SchoolSettings = { name: string; theme_config: { preset: ThemeKey } }
export function SettingsPage() {
  const [name, setName] = useState(''); const { theme, setTheme } = useTheme(); const [saved, setSaved] = useState(false)
  useEffect(() => { void api<SchoolSettings>('/school/settings').then((data) => { setName(data.name); if (data.theme_config.preset) setTheme(data.theme_config.preset) }) }, [setTheme])
  async function save(event: FormEvent) { event.preventDefault(); await Promise.all([api('/school/settings', { method: 'PATCH', body: JSON.stringify({ name }) }), api('/school/theme', { method: 'PATCH', body: JSON.stringify({ theme_preset: theme }) })]); setSaved(true) }
  return <><PageHeader title="School settings" description="Update the school profile and brand appearance" /><form onSubmit={save} className="max-w-3xl rounded-xl border bg-white"><div className="space-y-5 p-5"><label className="block max-w-md text-xs font-medium text-slate-600">School name<Input className="mt-1" value={name} onChange={(e) => setName(e.target.value)} /></label><div><p className="mb-2 text-xs font-medium text-slate-600">Appearance</p><ThemePicker value={theme} onChange={setTheme} /></div></div><div className="sticky bottom-0 flex items-center justify-between border-t bg-white px-5 py-3"><span className="text-xs text-emerald-600">{saved ? 'Changes saved' : ''}</span><Button>Save changes</Button></div></form></>
}
