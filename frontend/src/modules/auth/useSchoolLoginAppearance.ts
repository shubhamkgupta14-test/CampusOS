import { useEffect,useState,type CSSProperties } from 'react'
import { api } from '../../core/apiClient'
import { defaultLoginBranding,forgetLoginAppearance,rememberedLoginSchool,rememberLoginAppearance,safeLoginBranding,savedLoginAppearance,type LoginBranding,type SavedLoginAppearance } from './loginAppearanceCache'
export function useSchoolLoginAppearance(root:boolean,schoolCode:string):CSSProperties|null{
 const [remembered,setRemembered]=useState(rememberedLoginSchool)
 const [state,setState]=useState<SavedLoginAppearance|null>(savedLoginAppearance)
 const entered=schoolCode.trim().toUpperCase(),code=entered||remembered
 useEffect(()=>{
  if(root||!code)return
  const controller=new AbortController()
  const timer=window.setTimeout(()=>{void api<LoginBranding>(`/auth/school-branding?school_code=${encodeURIComponent(code)}`,{signal:controller.signal,suppressToast:true}).then(value=>{
   if(controller.signal.aborted)return
   const branding=safeLoginBranding(value)
   if(branding.school_code===code){rememberLoginAppearance(code,branding);setState({code,branding,savedAt:Date.now()});setRemembered(code)}
   else if(!entered&&code===remembered){forgetLoginAppearance();setRemembered('');setState(null)}
  }).catch(()=>undefined)},entered?350:0)
  return()=>{window.clearTimeout(timer);controller.abort()}
 },[root,code,entered,remembered])
 if(root)return null
 const branding=state&&(state.code===code||state.code===remembered)?state.branding:defaultLoginBranding
 return {backgroundImage:branding.cover_data?`linear-gradient(rgb(15 23 42 / 25%),rgb(15 23 42 / 25%)),url("${branding.cover_data}")`:`linear-gradient(135deg,${branding.primary}40,${branding.accent}25)`,backgroundColor:'#f8fafc'}
}
