import { useEffect, useState } from 'react'
import { AlertCircle, CheckCircle2, X } from 'lucide-react'
import { sessionIsClosed } from './sessionRequests'

type Toast = { id: number; message: string; tone: 'error' | 'success' }
type ToastEvent = CustomEvent<{ message: string; tone?: Toast['tone'] }>

export function showToast(message: string, tone: Toast['tone'] = 'error') {
  if (sessionIsClosed()) return
  window.dispatchEvent(new CustomEvent('campusos:toast', { detail: { message, tone } }))
}

export function ToastHost() {
  const [toasts, setToasts] = useState<Toast[]>([])
  useEffect(() => {
    const handleToast = (event: Event) => {
      const detail = (event as ToastEvent).detail
      const id = Date.now() + Math.random()
      setToasts((current) => [...current, { id, message: detail.message, tone: detail.tone ?? 'error' }])
      window.setTimeout(() => setToasts((current) => current.filter((toast) => toast.id !== id)), 4500)
    }
    window.addEventListener('campusos:toast', handleToast)
    return () => window.removeEventListener('campusos:toast', handleToast)
  }, [])
  return <div className="pointer-events-none fixed right-4 top-4 z-[100] flex w-[min(360px,calc(100vw-2rem))] flex-col gap-2" aria-live="polite">{toasts.map((toast) => <div key={toast.id} className={`pointer-events-auto flex items-start gap-3 rounded-xl border bg-white px-4 py-3 text-sm shadow-lg ${toast.tone === 'error' ? 'border-red-200 text-red-800' : 'border-emerald-200 text-emerald-800'}`} role="status"><span className="mt-0.5">{toast.tone === 'error' ? <AlertCircle size={16} /> : <CheckCircle2 size={16} />}</span><p className="min-w-0 flex-1">{toast.message}</p><button type="button" aria-label="Dismiss notification" onClick={() => setToasts((current) => current.filter((item) => item.id !== toast.id))}><X size={15} /></button></div>)}</div>
}
