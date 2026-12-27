import type { MonthCell } from './types'
export const MONTHS = ['Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun']
export function paise(value: string): number | null {
 const normalized = value.trim()
 if (!normalized) return 0
 if (!/^\d+(\.\d{0,2})?$/.test(normalized)) return null
 const [whole, decimal = ''] = normalized.split('.')
 const result = Number(whole) * 100 + Number(decimal.padEnd(2, '0'))
 return Number.isSafeInteger(result) ? result : null
}
export function amount(value: number) { return (value / 100).toFixed(2) }
export function currency(value: string) { return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 2 }).format(Number(value)) }
export function paidTone(charge: string, paid: string) { return Number(charge) <= 0 ? 'text-slate-400' : Number(paid) >= Number(charge) ? 'text-emerald-700' : Number(paid) > 0 ? 'text-amber-700' : 'text-rose-700' }
export function fifoPreview(value: string, months: MonthCell[]) {
 let remaining = paise(value)
 if (remaining === null) return { lines: [], error: 'Enter a valid amount with at most two decimal places.' }
 const lines: Array<{ label: string; month_key: string; amount: string }> = []
 for (const month of months) {
  const take = Math.min(remaining, paise(month.due) ?? 0)
  if (take > 0) lines.push({ label: month.label, month_key: month.key, amount: amount(take) })
  remaining -= take
 }
 return { lines, error: remaining > 0 ? 'Tuition amount exceeds outstanding monthly fees.' : '' }
}
