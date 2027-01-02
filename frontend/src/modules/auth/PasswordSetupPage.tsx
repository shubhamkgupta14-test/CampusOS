import {useState,type FormEvent} from 'react'
import {Navigate,useNavigate} from 'react-router-dom'
import {useAuth} from '../../core/AuthContext'
import {api} from '../../core/apiClient'
import {showToast} from '../../core/Toast'
import {FieldLabel} from '../../components/ui/FieldLabel'
import {PasswordInput} from '../../components/ui/PasswordInput'
import {Button} from '../../components/ui/Button'
import {FormSettingsSkeleton} from '../../components/ui/PageSkeletons'
export function PasswordSetupPage(){
 const {user,loading,login,logout}=useAuth(),navigate=useNavigate()
 const [password,setPassword]=useState(''),[confirm,setConfirm]=useState(''),[busy,setBusy]=useState(false)
 async function save(event:FormEvent){event.preventDefault();if(password!==confirm){showToast('Passwords do not match.');return}setBusy(true);try{await api('/profile/password/initial',{method:'POST',body:JSON.stringify({new_password:password})});const value=await login();navigate(value.mfa_setup_required?'/setup/mfa':value.role==='ROOT'?'/root/dashboard':'/dashboard',{replace:true})}catch{/* Shared toast */}finally{setBusy(false)}}
 if(loading)return <main className="mx-auto max-w-lg p-4"><FormSettingsSkeleton variant="auth"/></main>
 if(!user)return <Navigate to="/login" replace/>
 if(!user.must_set_password)return <Navigate to={user.mfa_setup_required?'/setup/mfa':user.role==='ROOT'?'/root/dashboard':'/dashboard'} replace/>
 return <main className="flex min-h-screen items-center justify-center bg-slate-100 p-4"><form onSubmit={event=>void save(event)} className="w-full max-w-[500px] space-y-5 rounded-xl border bg-white p-5 shadow-sm"><div><p className="text-xs font-semibold uppercase text-[var(--color-primary)]">Account setup</p><h1 className="mt-2 text-lg font-semibold">Set your permanent password</h1><p className="mt-2 text-sm text-slate-500">Choose a new password to finish setting up your account.</p></div><FieldLabel className="block text-xs text-slate-600">New password<PasswordInput required minLength={8} maxLength={128} autoComplete="new-password" value={password} onChange={event=>setPassword(event.target.value)} className="mt-1"/></FieldLabel><FieldLabel className="block text-xs text-slate-600">Confirm new password<PasswordInput required minLength={8} maxLength={128} autoComplete="new-password" value={confirm} onChange={event=>setConfirm(event.target.value)} className="mt-1"/></FieldLabel><div className="flex flex-wrap justify-end gap-2"><Button type="button" variant="secondary" onClick={logout}>Sign out</Button><Button disabled={busy}>{busy?'Saving...':'Continue'}</Button></div></form></main>
}
