import { describe, expect, it } from 'vitest'
import { structureSummary } from './structureSummary'
import type { Component } from './types'
const fees: Component[] = [
  { id: 'tuition', academic_session_id: 'session', class_id: 'class', name: 'Tuition', kind: 'MONTHLY', amount: '150.00', locked: false },
  { id: 'exam', academic_session_id: 'session', class_id: 'class', name: 'Exam', kind: 'OTHER', amount: '300.00', locked: false },
  { id: 'books', academic_session_id: 'session', class_id: 'class', name: 'Books', kind: 'OTHER', amount: '500.00', locked: false },
  { id: 'sports', academic_session_id: 'session', class_id: 'class', name: 'Sports', kind: 'OTHER', amount: '200.00', locked: false },
]
describe('printable fee structure', () => {
  it('totals annual tuition plus each Other component once', () => {
    const result = structureSummary(fees, '2026-07-01', '2027-06-30')
    expect(result.monthKeys).toHaveLength(12)
    expect(result.monthKeys[0]).toBe('2026-07')
    expect(result.monthKeys[11]).toBe('2027-06')
    expect(result.monthlyTotal).toBe(180000)
    expect(result.otherTotal).toBe(100000)
    expect(result.total).toBe(280000)
  })
  it('uses only the actual session months, including year boundaries', () => {
    const result = structureSummary(fees, '2026-12-01', '2027-01-31')
    expect(result.monthKeys).toEqual(['2026-12', '2027-01'])
    expect(result.monthlyTotal).toBe(30000)
    expect(result.total).toBe(130000)
  })
  it('supports Other-only structures and preserves input ordering', () => {
    const result = structureSummary(fees.slice(1), '2026-07-01', '2027-06-30')
    expect(result.monthly).toBeUndefined()
    expect(result.total).toBe(100000)
    expect(fees[1].name).toBe('Exam')
  })
  it('rejects an invalid or unsupported session period from the printable schedule', () => {
    expect(structureSummary(fees, '', '').monthKeys).toEqual([])
    expect(structureSummary(fees, '2026-07-01', '2027-07-31').monthKeys).toEqual([])
  })
})
