type Filter<T> = { key: string; value: (row: T) => string | number | string[] }
export function queryRows<T>(rows: T[], search: string, text: (row: T) => string, filters: Filter<T>[], selected: Record<string, string | string[]>, sort?: { value: (row: T) => string | number; direction: 'asc' | 'desc' }) {
 const terms = search.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean)
 const result = rows.filter((row) => terms.every((term) => text(row).toLocaleLowerCase().includes(term)) && filters.every((filter) => { const selection = [selected[filter.key] ?? []].flat().filter(Boolean); return !selection.length || selection.some((value) => [filter.value(row)].flat().map(String).includes(value)) }))
 if (sort) result.sort((a, b) => compare(sort.value(a), sort.value(b)) * (sort.direction === 'asc' ? 1 : -1))
 return result
}

function compare(a:string|number,b:string|number){return typeof a==='number'&&typeof b==='number'?a-b:String(a).localeCompare(String(b),undefined,{numeric:true,sensitivity:'base'})}
