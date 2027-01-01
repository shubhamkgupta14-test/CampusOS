import { useEffect, useState, type CSSProperties } from 'react'
import { api } from '../../core/apiClient'
type Branding={primary:string;accent:string;cover_data:string}
const fallback:Branding={primary:'#2563eb',accent:'#0ea5e9',cover_data:''}
export function useSchoolLoginAppearance(root:boolean,schoolCode:string):CSSProperties|null{
 const [state,setState]=useState<{code:string;branding:Branding}|null>(null)
 const code=schoolCode.trim().toUpperCase()
 useEffect(()=>{if(root||!code)return;const controller=new AbortController();const timer=window.setTimeout(()=>{void api<Branding>(`/auth/school-branding?school_code=${encodeURIComponent(code)}`,{signal:controller.signal,suppressToast:true}).then(branding=>{if(!controller.signal.aborted)setState({code,branding})}).catch(()=>undefined)},350);return()=>{window.clearTimeout(timer);controller.abort()}},[root,code])
 if(root)return null
 const branding=state?.code===code?state.branding:fallback
 const color=(value:string,otherwise:string)=>/^#[0-9a-f]{6}$/i.test(value)?value:otherwise
 const primary=color(branding.primary,fallback.primary),accent=color(branding.accent,fallback.accent)
 const cover=/^data:image\/(png|jpeg|webp);base64,/.test(branding.cover_data)?branding.cover_data:''
 return {backgroundImage:cover?`linear-gradient(rgb(15 23 42 / 25%),rgb(15 23 42 / 25%)),url("${cover}")`:`linear-gradient(135deg,${primary}40,${accent}25)`,backgroundColor:'#f8fafc'}
}
