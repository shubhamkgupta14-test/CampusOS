import { describe, expect, it } from 'vitest'
import { fifoPreview, paise, paidTone } from './money'
import type { MonthCell } from './types'
const months: MonthCell[] = ['Jul', 'Aug', 'Sep', 'Oct'].map((label, index) => ({ key: `2026-${index + 7}`, label, charge: '150.00', paid: '0.00', due: '150.00' }))
describe('fee collection preview', () => {
 it('matches the 500 rupee FIFO example', () => {
  expect(fifoPreview('500', months).lines.map((r) => [r.label, r.amount])).toEqual([['Jul', '150.00'], ['Aug', '150.00'], ['Sep', '150.00'], ['Oct', '50.00']])
 })
 it('uses integer paise for exact partial payments', () => {
  expect(paise('0.01')).toBe(1)
  expect(fifoPreview('150.01', months).lines.map((r) => r.amount)).toEqual(['150.00', '0.01'])
 })
 it('rejects excessive precision and overpayment', () => {
  expect(paise('1.001')).toBeNull()
  expect(paise('-1')).toBeNull()
  expect(fifoPreview('600.01', months).error).not.toBe('')
 })
 it('uses semantic paid, partial and due tones', () => {
  expect(paidTone('150', '150')).toBe('text-emerald-700')
  expect(paidTone('150', '50')).toBe('text-amber-700')
  expect(paidTone('150', '0')).toBe('text-rose-700')
 })
})
