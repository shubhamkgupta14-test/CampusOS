import { useEffect, useRef, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { Printer } from 'lucide-react'
import { Modal } from './Modal'
import { Button } from './Button'

export function PrintPreview({ title, onClose, children, size='lg', autoPrint=false }: { title: string; onClose: () => void; children: ReactNode;size?:'lg'|'xl';autoPrint?:boolean }) {
  const content=useRef<HTMLElement>(null)
  useEffect(()=>{if(!autoPrint)return;let cancelled=false;const timer=window.setTimeout(()=>{void Promise.all([...(Array.from(content.current?.querySelectorAll('img')??[]).map(image=>image.decode?.().catch(()=>undefined))),document.fonts?.ready]).then(()=>{if(!cancelled)window.print()})},0);return()=>{cancelled=true;window.clearTimeout(timer)}},[autoPrint])
  return createPortal(<div className="school-print-overlay"><Modal open title={title} size={size} onClose={onClose}><article ref={content} className="school-document-print bg-white text-slate-900">{children}</article><div className="mt-5 flex justify-end gap-2 print:hidden"><Button type="button" variant="secondary" onClick={onClose}>Close</Button><Button type="button" onClick={() => window.print()}><Printer size={15} className="mr-2" />Print / Save PDF</Button></div></Modal></div>, document.body)
}
