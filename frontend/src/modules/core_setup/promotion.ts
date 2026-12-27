type ClassOption = { id: string; name: string }
export function suggestNextClass(classes: ClassOption[], sourceId: string): string {
 const source = classes.find((item) => item.id === sourceId)
 if (!source) return ''
 const match = source.name.match(/\d+/)
 if (match) {
  const nextName = source.name.replace(/\d+/, String(Number(match[0]) + 1))
  const exact = classes.find((item) => item.name.trim().toLowerCase() === nextName.trim().toLowerCase())
  if (exact) return exact.id
 }
 const ordered = [...classes].sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }))
 return ordered[ordered.findIndex((item) => item.id === sourceId) + 1]?.id ?? ''
}
