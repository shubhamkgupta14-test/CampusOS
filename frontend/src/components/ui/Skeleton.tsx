import type { HTMLAttributes } from 'react'

/** Decorative placeholder. Its parent announces the loading state once. */
export function Skeleton({ className = '', ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div {...props} aria-hidden="true" className={`animate-pulse rounded-md bg-slate-200/70 motion-reduce:animate-none ${className}`} />
}
