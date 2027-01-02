import { X } from 'lucide-react'
import { useEffect, useId, useRef, type ReactNode } from 'react'
import { lockPageScroll } from './scrollLock'
const modalStack:string[]=[]
export function Modal({ open, title, children, onClose, size = 'md' }: { open: boolean; title: string; children: ReactNode; onClose: () => void; size?: 'sm' | 'md' | 'lg' | 'xl' }) {
  const titleId=useId(),card=useRef<HTMLDivElement>(null),closeRef=useRef(onClose)
  closeRef.current=onClose
  useEffect(()=>{if(!open)return;const previous=document.activeElement as HTMLElement|null;modalStack.push(titleId);const keyboard=(event:KeyboardEvent)=>{if(modalStack.at(-1)!==titleId)return;if(event.key==='Escape'&&!event.defaultPrevented){event.preventDefault();closeRef.current()}if(event.key==='Tab'){const items=[...card.current?.querySelectorAll<HTMLElement>('button:not([disabled]),input:not([disabled]):not([aria-hidden]),textarea:not([disabled]),a[href],[tabindex="0"]')??[]];const first=items[0],last=items.at(-1);if(!card.current?.contains(document.activeElement)||(event.shiftKey&&document.activeElement===first)||(!event.shiftKey&&document.activeElement===last)){event.preventDefault();(event.shiftKey?last:first)?.focus()}}};document.addEventListener('keydown',keyboard);card.current?.querySelector<HTMLElement>('button')?.focus({preventScroll:true});return()=>{modalStack.splice(modalStack.indexOf(titleId),1);document.removeEventListener('keydown',keyboard);if(previous?.isConnected)previous.focus({preventScroll:true})}},[open,titleId])
  useEffect(()=>{if(open)return lockPageScroll()},[open])
  if (!open) return null
  const widths = { sm: 'max-w-[380px]', md: 'max-w-[500px]', lg: 'max-w-[780px]', xl: 'max-w-[1000px]' }
  return <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-2 sm:p-4" role="dialog" aria-modal="true" aria-labelledby={titleId}><div ref={card} className={`w-full min-w-0 ${widths[size]} max-h-[calc(100dvh-1rem)] sm:max-h-[90dvh] overflow-y-auto overscroll-contain rounded-xl bg-white shadow-xl`}><div className="sticky top-0 z-10 flex min-h-12 shrink-0 items-center justify-between gap-3 border-b bg-white px-4 py-3 sm:px-5"><h2 id={titleId} className="min-w-0 break-words text-sm font-semibold sm:text-base">{title}</h2><button type="button" aria-label="Close modal" onClick={onClose} className="rounded p-1 text-slate-500 hover:bg-slate-100"><X size={18} /></button></div><div className="min-w-0 p-4 sm:p-5">{children}</div></div></div>
}
