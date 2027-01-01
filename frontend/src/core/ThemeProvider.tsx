import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { rememberSchoolLoginAppearance } from '../modules/auth/loginAppearanceCache'
import { api } from './apiClient'
import { useAuth } from './AuthContext'

export const themes = {
  ocean_blue: { name: 'Ocean Blue', primary: '#2563EB', accent: '#0EA5E9', sidebar: '#0F172A' },
  emerald: { name: 'Emerald Campus', primary: '#059669', accent: '#10B981', sidebar: '#064E3B' },
  royal_indigo: { name: 'Royal Indigo', primary: '#4F46E5', accent: '#818CF8', sidebar: '#1E1B4B' },
  sunset_amber: { name: 'Sunset Amber', primary: '#D97706', accent: '#F59E0B', sidebar: '#292524' },
  crimson_classic: { name: 'Crimson Classic', primary: '#DC2626', accent: '#F87171', sidebar: '#1F2937' },
  slate_dark: { name: 'Slate Dark', primary: '#3B82F6', accent: '#38BDF8', sidebar: '#09090B' },
} as const
export type ThemeKey = keyof typeof themes
export type SchoolBranding = { active_session_name?: string | null; id: string; name: string; school_code: string; bundle_code?: string; module_codes?: string[]; theme_config: Record<string, unknown> & { preset?: ThemeKey } }
type BrandingState = { schoolId: string | null; school: SchoolBranding | null; theme: ThemeKey; loading: boolean }
type ThemeValue = { theme: ThemeKey; school: SchoolBranding | null; schoolLoading: boolean; applySchool: (school: SchoolBranding) => void }
const Context = createContext<ThemeValue>({ theme: 'ocean_blue', school: null, schoolLoading: false, applySchool: () => undefined })
function savedTheme(school: SchoolBranding): ThemeKey {
  const preset = school.theme_config.preset
  return preset && Object.hasOwn(themes, preset) ? preset : 'ocean_blue'
}
export function ThemeProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth()
  const [sessionRevision, setSessionRevision] = useState(0)
  useEffect(() => { const refresh = () => setSessionRevision(value => value + 1); window.addEventListener('campusos:session-changed', refresh); return () => window.removeEventListener('campusos:session-changed', refresh) }, [])
  const schoolId = user && user.role !== 'ROOT' ? user.school_id : null
  const [branding, setBranding] = useState<BrandingState>({ schoolId: null, school: null, theme: 'ocean_blue', loading: false })
  const current = branding.schoolId === schoolId
  const theme = schoolId && current ? branding.theme : 'ocean_blue'
  const school = schoolId && current ? branding.school : null
  const schoolLoading = Boolean(schoolId && (!current || branding.loading))
  const applySchool = useCallback((value: SchoolBranding) => {
    if (schoolId && value.id === schoolId) {rememberSchoolLoginAppearance(value);setBranding({ schoolId, school: value, theme: savedTheme(value), loading: false })}
  }, [schoolId])
  useEffect(() => { const value = themes[theme]; const root = document.documentElement; root.style.setProperty('--color-primary', value.primary); root.style.setProperty('--color-accent', value.accent); root.style.setProperty('--color-sidebar-bg', value.sidebar) }, [theme])
  useEffect(() => {
    const controller = new AbortController()
    let cancelled = false
    setBranding({ schoolId, school: null, theme: 'ocean_blue', loading: Boolean(schoolId) })
    if (schoolId) {
      void api<SchoolBranding>(user?.role === 'GLOBAL_ADMIN' ? '/school/settings' : '/school/branding', { suppressToast: true, signal: controller.signal }).then((value) => {
        if (!cancelled && value.id === schoolId) {rememberSchoolLoginAppearance(value);setBranding({ schoolId, school: value, theme: savedTheme(value), loading: false })}
      }).catch(() => undefined).finally(() => {
        if (!cancelled) setBranding((previous) => ({ ...previous, loading: false }))
      })
    }
    return () => { cancelled = true; controller.abort() }
  }, [user, schoolId, sessionRevision])
  return <Context.Provider value={{ theme, school, schoolLoading, applySchool }}>{children}</Context.Provider>
}
export const useTheme = () => useContext(Context)
