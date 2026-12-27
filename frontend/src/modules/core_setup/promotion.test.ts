import { describe, expect, it } from 'vitest'
import { suggestNextClass } from './promotion'
describe('next class suggestion', () => {
 it('prefers the actual next grade over list order', () => {
  expect(suggestNextClass([{ id: 'ten', name: '10' }, { id: 'five', name: '5' }, { id: 'six', name: '6' }], 'five')).toBe('six')
 })
 it('preserves grade prefixes', () => {
  expect(suggestNextClass([{ id: 'five', name: 'Grade 5' }, { id: 'six', name: 'Grade 6' }], 'five')).toBe('six')
 })
 it('leaves the last class blank for an explicit pass-out decision', () => {
  expect(suggestNextClass([{ id: 'last', name: '12' }], 'last')).toBe('')
 })
 it('does not mutate class ordering', () => {
  const classes = [{ id: 'ten', name: '10' }, { id: 'two', name: '2' }]
  suggestNextClass(classes, 'two')
  expect(classes[0].id).toBe('ten')
 })
})
