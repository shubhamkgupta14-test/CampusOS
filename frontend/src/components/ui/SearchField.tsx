import { FieldLabel } from './FieldLabel'
import { Search } from 'lucide-react'
import { Input } from './Input'
export function SearchField({label='Search',value,onChange,placeholder='Search records',ariaLabel=label,className=''}:{label?:string;value:string;onChange:(value:string)=>void;placeholder?:string;ariaLabel?:string;className?:string}) {
 return <FieldLabel data-search-field className={`w-full min-w-0 sm:w-[240px] sm:flex-none text-xs font-medium text-slate-500 ${className}`}>{label}<div className="relative mt-1"><Search size={15} className="absolute left-3 top-3 text-slate-400"/><Input aria-label={ariaLabel} inputSize="lg" className="pl-9" value={value} onChange={e=>onChange(e.target.value)} placeholder={placeholder}/></div></FieldLabel>
}
