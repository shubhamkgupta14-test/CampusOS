import { api } from '../../core/apiClient'
import type { SchoolRecord } from './types'
export async function loadSchools() {
 const schools: SchoolRecord[] = []
 let total = 0
 do {
  const page = await api<{ items: SchoolRecord[]; total: number }>(`/root/schools?offset=${schools.length}&limit=100`)
  schools.push(...page.items)
  total = page.total
  if (!page.items.length) break
 } while (schools.length < total)
 return schools
}
