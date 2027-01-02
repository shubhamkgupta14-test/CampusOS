/** Cancel private requests and discard responses belonging to a previous session. */
let generation = 0
let closed = false
const pending = new Set<AbortController>()
let logoutRequest: Promise<void> | null = null

export function trackLogout(request: Promise<void>) {
  logoutRequest = request
  void request.finally(() => { if (logoutRequest === request) logoutRequest = null })
}
export function waitForLogout() { return logoutRequest }

export function sessionIsClosed() { return closed }
export function isSessionCancellation(error: unknown) { return error instanceof Error && error.name === 'AbortError' }
export function closeSessionRequests() {
  closed = true
  generation += 1
  pending.forEach((controller) => controller.abort())
  pending.clear()
}
export function openSessionRequests() {
  generation += 1
  closed = false
  pending.forEach((controller) => controller.abort())
  pending.clear()
}
export function privateRequest(path: string) {
  return path === '/auth/me' || /^\/(school|users|profile|data-explorer|audit-logs|migration)(\/|\?|$)/.test(path) || (path.startsWith('/root/') && !path.startsWith('/root/schools/invitations/'))
}
export function trackSessionRequest(path: string, signal?: AbortSignal | null) {
  if (!privateRequest(path)) return { signal, check: () => undefined, done: () => undefined }
  const requestGeneration = generation
  const controller = new AbortController()
  const abort = () => controller.abort()
  if (closed || signal?.aborted) controller.abort()
  signal?.addEventListener('abort', abort, { once: true })
  pending.add(controller)
  return {
    signal: controller.signal,
    check: () => { if (controller.signal.aborted || generation !== requestGeneration || closed) throw new DOMException('Request cancelled after session change', 'AbortError') },
    done: () => { pending.delete(controller); signal?.removeEventListener('abort', abort) },
  }
}
