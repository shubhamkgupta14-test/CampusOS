import { useState, type InputHTMLAttributes } from 'react'
import { Eye, EyeOff } from 'lucide-react'
import { Input } from './Input'
export function PasswordInput(props: InputHTMLAttributes<HTMLInputElement> & { inputSize?: 'md' | 'lg' }) {
  const [shown, setShown] = useState(false)
  return <div className="relative"><Input {...props} type={shown ? 'text' : 'password'} className="pr-10" /><button type="button" aria-label={shown ? 'Hide password' : 'Show password'} onClick={() => setShown(!shown)} className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-slate-500 hover:bg-slate-100">{shown ? <EyeOff size={16} /> : <Eye size={16} />}</button></div>
}
