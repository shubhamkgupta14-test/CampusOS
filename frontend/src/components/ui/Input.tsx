import { forwardRef, type InputHTMLAttributes } from 'react'
export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement> & { inputSize?: 'md' | 'lg' }>(({ inputSize = 'md', className = '', ...props }, ref) => (
  <input ref={ref} className={`w-full rounded-lg border border-slate-300 bg-white px-3 text-sm outline-none transition focus:border-[var(--color-primary)] focus:ring-2 focus:ring-blue-100 ${inputSize === 'lg' ? 'h-10' : 'h-9'} ${className}`} {...props} />
))
Input.displayName = 'Input'
