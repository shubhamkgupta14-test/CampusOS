export type LoginBranding={primary:string;accent:string;cover_data:string;school_code:string}
export type SavedLoginAppearance={code:string;branding:LoginBranding;savedAt:number}
const cookieName='campusos_login_school',storageKey='campusos_login_appearance_v1'
const retentionSeconds=365*24*60*60
export const defaultLoginBranding:LoginBranding={primary:'#2563eb',accent:'#0ea5e9',cover_data:'',school_code:''}
const validCode=(code:string)=>/^[A-Z0-9-]{2,32}$/.test(code)
export function safeLoginBranding(value:Partial<LoginBranding>):LoginBranding{
 const color=(v:unknown,fallback:string)=>typeof v==='string'&&/^#[0-9a-f]{6}$/i.test(v)?v:fallback
 const cover=typeof value.cover_data==='string'&&value.cover_data.length<=2800000&&/^data:image\/(?:png|jpeg|webp);base64,[A-Za-z0-9+/=\r\n]+$/.test(value.cover_data)?value.cover_data:''
 const code=typeof value.school_code==='string'?value.school_code.toUpperCase():''
 return {primary:color(value.primary,defaultLoginBranding.primary),accent:color(value.accent,defaultLoginBranding.accent),cover_data:cover,school_code:validCode(code)?code:''}
}
export function rememberedLoginSchool():string{
 try{const raw=document.cookie.split(';').map(item=>item.trim()).find(item=>item.startsWith(`${cookieName}=`))?.slice(cookieName.length+1);const code=decodeURIComponent(raw??'').toUpperCase();return validCode(code)?code:''}catch{return ''}
}
export function savedLoginAppearance():SavedLoginAppearance|null{
 try{const raw=window.localStorage.getItem(storageKey);if(!raw||raw.length>2810000)return null;const value=JSON.parse(raw);if(!value||typeof value.code!=='string'||!validCode(value.code)||typeof value.savedAt!=='number'||(!Number.isFinite(value.savedAt)||Date.now()-value.savedAt>retentionSeconds*1000)||!value.branding||typeof value.branding!=='object')return null;const branding=safeLoginBranding(value.branding);return branding.school_code===value.code?{code:value.code,branding,savedAt:value.savedAt}:null}catch{return null}
}
export function rememberLoginAppearance(code:string,branding:Partial<LoginBranding>){
 const normalized=code.trim().toUpperCase();if(!validCode(normalized))return
 const saved={code:normalized,branding:safeLoginBranding({...branding,school_code:normalized}),savedAt:Date.now()}
 try{document.cookie=`${cookieName}=${encodeURIComponent(normalized)}; Max-Age=${retentionSeconds}; Path=/; SameSite=Lax${window.location.protocol==='https:'?'; Secure':''}`}catch{/* Cookie storage can be disabled. */}
 try{window.localStorage.setItem(storageKey,JSON.stringify(saved))}catch{/* Quota/private-mode failures retain the cookie for a normal network lookup. */}
}
export function rememberSchoolLoginAppearance(school:{school_code:string;theme_config:Record<string,unknown>}){
 rememberLoginAppearance(school.school_code,{primary:String(school.theme_config.primary??defaultLoginBranding.primary),accent:String(school.theme_config.accent??defaultLoginBranding.accent),cover_data:String(school.theme_config.login_cover_data??'')})
}
export function forgetLoginAppearance(){
 try{document.cookie=`${cookieName}=; Max-Age=0; Path=/; SameSite=Lax`;window.localStorage.removeItem(storageKey)}catch{/* Storage may be unavailable. */}
}
