import { FieldLabel } from './FieldLabel'
import { Badge } from './Badge'
import { Children, cloneElement, isValidElement, useEffect, useId, useRef, useState, type ReactNode } from 'react'
import { createPortal, flushSync } from 'react-dom'
import { SlidersHorizontal, X } from 'lucide-react'
import { Button } from './Button'

export function FilterPanel({ children, active = 0, onClear, onApply }: { children: ReactNode; active?: number; onClear?: () => void; onApply?: () => void }) {
  const [open, setOpen] = useState(false)
  const titleId = useId()
  const [draft,setDraft]=useState<Record<string,unknown>>({}),[cleared,setCleared]=useState(false)
  const pending=useRef(new Map<string,unknown>()),handlers=useRef(new Map<string,(value:unknown)=>void>()),applyRef=useRef(onApply)
  applyRef.current=onApply
  function controls(nodes:ReactNode,path='root'):ReactNode{return Children.map(nodes,(node,i)=>{
    if(!isValidElement<{value?:unknown;checked?:boolean;children?:ReactNode;onChange?:(v:unknown)=>void;set?:(v:unknown)=>void}>(node))return node
    const key=`${path}.${i}`,fn=node.props.onChange??node.props.set,props:Record<string,unknown>={}
    if(fn&&('value' in node.props||'checked' in node.props)){
      handlers.current.set(key,fn)
      const initial=node.props.checked??node.props.value
      const value=key in draft?draft[key]:cleared?(Array.isArray(initial)?[]:typeof initial==='boolean'?false:''):initial
      props['checked' in node.props?'checked':'value']=value
      props[node.props.onChange?'onChange':'set']=(arg:unknown)=>{
        const event=arg as {target?:{value:unknown;checked:boolean;type:string}}
        const next=event?.target?(event.target.type==='checkbox'?event.target.checked:event.target.value):arg
        const saved=event?.target?{target:{value:event.target.value,checked:event.target.checked,type:event.target.type},currentTarget:{value:event.target.value,checked:event.target.checked}}:arg
        pending.current.set(key,saved);setDraft(current=>({...current,[key]:next}))
      }
    }
    if(node.props.children)props.children=controls(node.props.children,key)
    return cloneElement(node,props)
  })}
  function apply(){if(cleared&&onClear)flushSync(onClear);for(const [key,value] of pending.current)flushSync(()=>handlers.current.get(key)?.(value));applyRef.current?.();setOpen(false)}
  useEffect(() => {
    if (!open) return
    const previous = document.activeElement as HTMLElement | null
    const overflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const keyboard = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
      if (event.key !== 'Tab') return
      const items = [...document.querySelectorAll<HTMLElement>(`[data-filter-panel="${titleId}"] button, [data-filter-panel="${titleId}"] input, [data-filter-panel="${titleId}"] select`)].filter((item) => !item.hasAttribute('disabled'))
      const first = items[0], last = items.at(-1)
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
    }
    document.addEventListener('keydown', keyboard)
    document.querySelector<HTMLElement>(`[data-filter-panel="${titleId}"] button`)?.focus()
    return () => { document.body.style.overflow = overflow; document.removeEventListener('keydown', keyboard); previous?.focus() }
  }, [open, titleId])
  return <><Button type="button" variant="secondary" aria-label="More filters" title="More filters" onClick={() => {pending.current.clear();setDraft({});setCleared(false);setOpen(true)}}><SlidersHorizontal size={16} />{active > 0 && <span className="ml-1.5"><Badge tone="info">{active}</Badge></span>}</Button>{open && createPortal(<div className="fixed inset-0 z-[80] bg-slate-950/35" onMouseDown={(event) => { if (event.target === event.currentTarget) setOpen(false) }}><aside role="dialog" aria-modal="true" aria-labelledby={titleId} data-filter-panel={titleId} className="absolute inset-y-0 right-0 flex w-full max-w-[380px] flex-col bg-white shadow-2xl"><header className="flex items-center justify-between border-b p-5"><h2 id={titleId} className="text-base font-semibold">More filters</h2><button type="button" aria-label="Close filters" onClick={() => setOpen(false)} className="rounded-lg p-2 hover:bg-slate-100"><X size={18} /></button></header><div className="flex-1 space-y-5 overflow-y-auto p-5 [&_[data-dropdown]]:h-10 [&_[data-dropdown]]:w-full [&_input:not([type=checkbox])]:h-10">{controls(children)}</div><footer className="flex justify-between border-t p-4">{onClear && <Button variant="ghost" onClick={()=>{pending.current.clear();setDraft({});setCleared(true)}}>Clear filters</Button>}<Button onClick={apply}>Apply filter</Button></footer></aside></div>, document.body)}</>
}

export function MultiFilter({ label, value, options, onChange }: { label: string; value: string[]; options: { id: string; name: string }[]; onChange: (value: string[]) => void }) {
  return <fieldset><legend className="mb-2 text-xs font-semibold text-slate-600">{label}</legend><div className="max-h-48 space-y-1 overflow-y-auto rounded-lg border p-2">{options.map((option) => <FieldLabel key={option.id} className="flex cursor-pointer items-center gap-2 rounded px-2 py-1.5 text-sm text-slate-700 hover:bg-slate-50"><input type="checkbox" checked={value.includes(option.id)} onChange={(event) => onChange(event.target.checked ? [...value, option.id] : value.filter((item) => item !== option.id))} />{option.name}</FieldLabel>)}{!options.length && <p className="p-2 text-xs text-slate-400">No options available.</p>}</div></fieldset>
}
