/** FastAPI validation details can be arrays; never pass objects to toast rendering. */
export function apiErrorMessage(detail: unknown): string {
  if (typeof detail === 'string') return detail
  if (detail && typeof detail === 'object' && 'message' in detail && typeof detail.message === 'string') return detail.message
  if (Array.isArray(detail)) {
    const messages = detail.flatMap((item: unknown) => {
      if (!item || typeof item !== 'object' || !('msg' in item) || typeof item.msg !== 'string') return []
      const location = 'loc' in item && Array.isArray(item.loc) ? item.loc.filter((key) => key !== 'body').join(' → ') : ''
      return [location ? `${location}: ${item.msg}` : item.msg]
    })
    if (messages.length) return messages.join('. ')
  }
  return 'Request failed. Please try again.'
}
