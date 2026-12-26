import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'

export const themes = {
  ocean_blue: { name: 'Ocean Blue', primary: '#2563EB', accent: '#0EA5E9', sidebar: '#0F172A' },
  emerald: { name: 'Emerald Campus', primary: '#059669', accent: '#10B981', sidebar: '#064E3B' },
  royal_indigo: { name: 'Royal Indigo', primary: '#4F46E5', accent: '#818CF8', sidebar: '#1E1B4B' },
  sunset_amber: { name: 'Sunset Amber', primary: '#D97706', accent: '#F59E0B', sidebar: '#292524' },
  crimson_classic: { name: 'Crimson Classic', primary: '#DC2626', accent: '#F87171', sidebar: '#1F2937' },
  slate_dark: { name: 'Slate Dark', primary: '#3B82F6', accent: '#38BDF8', sidebar: '#09090B' },
} as const
export type ThemeKey = keyof typeof themes
type ThemeValue = { theme: ThemeKey; setTheme: (key: ThemeKey) => void }
const Context = createContext<ThemeValue>({ theme: 'ocean_blue', setTheme: () => undefined })
export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<ThemeKey>('ocean_blue')
  useEffect(() => { const value = themes[theme]; const root = document.documentElement; root.style.setProperty('--color-primary', value.primary); root.style.setProperty('--color-accent', value.accent); root.style.setProperty('--color-sidebar-bg', value.sidebar) }, [theme])
  return <Context.Provider value={{ theme, setTheme }}>{children}</Context.Provider>
}
export const useTheme = () => useContext(Context)
