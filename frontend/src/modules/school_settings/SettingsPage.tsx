import { FormSettingsSkeleton } from '../../components/ui/PageSkeletons'
import { isSessionCancellation } from '../../core/sessionRequests'
import { AccountsPanel } from '../users/AccountsPanel'
import { useEffect, useState, type FormEvent } from 'react'
import { api } from '../../core/apiClient'
import { showToast } from '../../core/Toast'
import { type SchoolBranding, type ThemeKey, useTheme } from '../../core/ThemeProvider'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { PageHeader } from '../../components/ui/PageHeader'
import { ThemePicker } from '../../components/ui/ThemePicker'

export function SettingsPage() {
  const [tab, setTab] = useState('school')
  const { school, schoolLoading, theme, applySchool } = useTheme()
  const [metadata,setMetadata]=useState({address:'',affiliation_no:''})
  const [name, setName] = useState('')
  const [draftTheme, setDraftTheme] = useState<ThemeKey>(theme)
  const [saved, setSaved] = useState(false)
  const [saving, setSaving] = useState(false)
  useEffect(() => {
    if (school) { setName(school.name);setMetadata({address:String(school.theme_config.address??''),affiliation_no:String(school.theme_config.affiliation_no??'')}); setDraftTheme(theme) }
  }, [school, theme])
  async function save(event: FormEvent) {
    event.preventDefault()
    if (!school || saving) return
    setSaving(true); setSaved(false)
    try {
      const updated = await api<SchoolBranding>('/school/settings', { method: 'PATCH', body: JSON.stringify({ name: name.trim(), ...metadata, theme_preset: draftTheme }), suppressToast: true })
      applySchool(updated); setSaved(true)
      showToast('School settings saved.', 'success')
    } catch (error) { if (isSessionCancellation(error)) return; showToast(error instanceof Error ? error.message : 'Unable to save school settings. Please try again.') }
    finally { setSaving(false) }
  }
  if (schoolLoading) return <FormSettingsSkeleton />
  return <><PageHeader title="School settings" description="Update the school profile and brand appearance" /><div className="mb-5 flex gap-2"><Button variant={tab === 'school' ? 'primary' : 'secondary'} onClick={() => setTab('school')}>School & appearance</Button>{school?.bundle_code === 'BASIC' && <Button variant={tab === 'users' ? 'primary' : 'secondary'} onClick={() => setTab('users')}>Users</Button>}</div>{tab === 'users' ? <AccountsPanel /> : <form onSubmit={save} className="max-w-3xl rounded-xl border bg-white"><fieldset disabled={schoolLoading || !school || saving} className="space-y-5 p-5 disabled:opacity-60"><label className="block max-w-md text-xs font-medium text-slate-600">School name<Input className="mt-1" required minLength={2} maxLength={160} value={name} onChange={(e) => { setName(e.target.value); setSaved(false) }} /></label><div className="grid gap-4 sm:grid-cols-2">{(['address','affiliation_no'] as const).map(key=><label className="block text-xs text-slate-600" key={key}>{key==='address'?'School address (documents)':'Affiliation number'}<Input className="mt-1" value={metadata[key]} maxLength={key==='address'?500:100} onChange={e=>{setMetadata(m=>({...m,[key]:e.target.value}));setSaved(false)}}/></label>)}</div><div><p className="mb-2 text-xs font-medium text-slate-600">Appearance</p><ThemePicker value={draftTheme} onChange={(value) => { setDraftTheme(value); setSaved(false) }} /></div></fieldset><div className="sticky bottom-0 flex items-center justify-between border-t bg-white px-5 py-3"><span role="status" className="text-xs text-emerald-600">{saved ? 'Changes saved' : ''}</span><Button disabled={schoolLoading || !school || saving}>{saving ? 'Saving...' : 'Save changes'}</Button></div></form>}</>
}
