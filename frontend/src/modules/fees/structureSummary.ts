import { paise } from './money'
import type { Component } from './types'

export function structureSummary(components: Component[], startDate: string, endDate: string) {
  const [startYear, startMonth] = startDate.split('-').map(Number)
  const [endYear, endMonth] = endDate.split('-').map(Number)
  const first = startYear * 12 + startMonth - 1
  const last = endYear * 12 + endMonth - 1
  const count = last - first + 1
  const monthKeys: string[] = []
  if (Number.isFinite(count) && count > 0 && count <= 12) {
    for (let offset = first; offset <= last; offset++) {
      monthKeys.push(`${Math.floor(offset / 12)}-${String(offset % 12 + 1).padStart(2, '0')}`)
    }
  }
  const monthly = components.find((c) => c.kind === 'MONTHLY')
  const other = components.filter((c) => c.kind === 'OTHER').sort((a, b) => a.name.localeCompare(b.name))
  const monthlyRate = monthly ? paise(monthly.amount) ?? 0 : 0
  const monthlyTotal = monthlyRate * monthKeys.length
  const otherTotal = other.reduce((sum, c) => sum + (paise(c.amount) ?? 0), 0)
  return { monthly, other, monthKeys, monthlyRate, monthlyTotal, otherTotal, total: monthlyTotal + otherTotal }
}
