export type CheckResult = { ok: boolean; detail: string }

// Calls one API endpoint and reports whether it answered with a 2xx status.
// Never throws: if the API is down, the result says so.
export async function checkEndpoint(path: string): Promise<CheckResult> {
  try {
    const response = await fetch(path)
    const body: unknown = await response.json()
    return { ok: response.ok, detail: JSON.stringify(body) }
  } catch {
    return { ok: false, detail: 'API not reachable' }
  }
}
