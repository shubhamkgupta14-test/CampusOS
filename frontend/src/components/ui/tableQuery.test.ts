import { describe, expect, it } from 'vitest'
import { queryRows } from './tableQuery'
const rows = [
 { name: 'Student 10', class: '5', section: 'A', status: 'ACTIVE', subjects: ['Math', 'Science'] },
 { name: 'Student 2', class: '5', section: '-', status: 'ACTIVE', subjects: ['Math'] },
 { name: 'Student 1', class: '6', section: 'B', status: 'INACTIVE', subjects: ['Science'] },
]
const filters = [{ key: 'class', value: (row: typeof rows[number]) => row.class }, { key: 'section', value: (row: typeof rows[number]) => row.section }, { key: 'subject', value: (row: typeof rows[number]) => row.subjects }]
describe('list search, filters and sorting', () => {
 it('combines multiple choices within each filter and intersects separate filters', () => {
  expect(queryRows(rows, '', (r) => r.name, filters, { class: ['5', '6'], subject: ['Science'] })).toEqual([rows[0], rows[2]])
  expect(queryRows(rows, '', (r) => r.name, filters, { class: [], subject: ['Math', 'Science'] })).toEqual(rows)
 })
 it('combines case-insensitive multi-word search with exact filters', () => {
  expect(queryRows(rows, ' STUDENT  10 ', (r) => r.name, filters, { class: '5', section: 'A' })).toEqual([rows[0]])
 })
 it('matches subjects independently in multi-value filters', () => {
  expect(queryRows(rows, '', (r) => r.name, filters, { subject: 'Science' })).toEqual([rows[0], rows[2]])
 })
 it('keeps missing-section groups filterable', () => {
  expect(queryRows(rows, '', (r) => r.name, filters, { section: '-' })).toEqual([rows[1]])
 })
 it('sorts naturally without mutating source order', () => {
  expect(queryRows(rows, '', (r) => r.name, [], {}, { value: (r) => r.name, direction: 'asc' }).map((r) => r.name)).toEqual(['Student 1', 'Student 2', 'Student 10'])
  expect(rows[0].name).toBe('Student 10')
 })
 it('returns no matches and restores original rows after clearing', () => {
  expect(queryRows(rows, 'missing', (r) => r.name, [], {})).toEqual([])
  expect(queryRows(rows, '', (r) => r.name, [], {})).toEqual(rows)
 })
})

it('sorts decimal numeric values as numbers',()=>{
 const data=[{amount:10.2},{amount:10.15},{amount:2}]
 expect(queryRows(data,'',()=>'',[],{},{value:r=>r.amount,direction:'asc'}).map(r=>r.amount)).toEqual([2,10.15,10.2])
})
