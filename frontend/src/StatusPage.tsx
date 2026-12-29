import { useEffect, useState } from 'react'
import { checkEndpoint, type CheckResult } from './api'

const CHECKS = [
  { label: 'API is running', path: '/api/v1/health' },
  { label: 'Database is ready', path: '/api/v1/ready' },
  { label: 'API version', path: '/api/v1/version' },
]

type Snapshot = { round: number; results: Record<string, CheckResult> }

export default function StatusPage() {
  // `round` goes up each time the user presses "Check again".
  const [round, setRound] = useState(0)
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null)

  useEffect(() => {
    let cancelled = false
    async function run() {
      const entries = await Promise.all(
        CHECKS.map(async (check) => [check.path, await checkEndpoint(check.path)] as const),
      )
      if (!cancelled) setSnapshot({ round, results: Object.fromEntries(entries) })
    }
    void run()
    return () => {
      cancelled = true
    }
  }, [round])

  // Still waiting if the newest answers are from an older round.
  const loading = snapshot?.round !== round
  const results = snapshot?.results ?? {}

  return (
    <main className="min-h-screen bg-slate-900 p-8 text-slate-100">
      <h1 className="text-3xl font-bold">CCTV Forensics</h1>
      <p className="mt-2 text-slate-400">System status</p>

      <ul className="mt-6 max-w-xl space-y-3">
        {CHECKS.map((check) => {
          const result = results[check.path]
          const colour = !result
            ? 'bg-slate-500'
            : result.ok
              ? 'bg-green-500'
              : 'bg-red-500'
          return (
            <li key={check.path} className="rounded-lg bg-slate-800 p-4">
              <div className="flex items-center gap-3">
                <span className={`h-3 w-3 rounded-full ${colour}`} />
                <span className="font-semibold">{check.label}</span>
              </div>
              <p className="mt-1 font-mono text-sm text-slate-400">
                {result ? result.detail : 'checking...'}
              </p>
            </li>
          )
        })}
      </ul>

      <button
        onClick={() => setRound(round + 1)}
        disabled={loading}
        className="mt-6 rounded-lg bg-blue-600 px-4 py-2 font-semibold hover:bg-blue-500 disabled:opacity-50"
      >
        {loading ? 'Checking...' : 'Check again'}
      </button>
    </main>
  )
}
