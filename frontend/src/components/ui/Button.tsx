import type { ButtonHTMLAttributes } from 'react'

type Props = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'secondary' | 'ghost' | 'danger'; size?: 'sm' | 'md' | 'lg'; fullWidth?: boolean }
export function Button({ variant = 'primary', size = 'md', fullWidth, className = '', ...props }: Props) {
  const variants = { primary: 'text-white hover:brightness-95', secondary: 'border border-slate-300 bg-white text-slate-700 hover:bg-slate-50', ghost: 'text-slate-600 hover:bg-slate-100', danger: 'bg-red-600 text-white hover:bg-red-700' }
  const sizes = { sm: 'h-8 px-3 text-xs', md: 'h-9 px-3.5 text-sm', lg: 'h-10 px-4 text-sm' }
  const style = variant === 'primary' ? { backgroundColor: 'var(--color-primary)' } : undefined
  return <button style={style} className={`inline-flex items-center justify-center whitespace-nowrap rounded-lg font-medium transition disabled:cursor-not-allowed disabled:opacity-50 ${variants[variant]} ${sizes[size]} ${fullWidth ? 'w-full' : 'w-fit'} ${className}`} {...props} />
}
