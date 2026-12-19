import { useEffect, useState } from 'react'

type Health = { status: string; cache: string; version: string }
type BackendState =
  | { kind: 'loading' }
  | { kind: 'ok'; data: Health }
  | { kind: 'error' }

function BackendStatus() {
  const [state, setState] = useState<BackendState>({ kind: 'loading' })

  useEffect(() => {
    fetch('/api/health')
      .then((res) => (res.ok ? res.json() : Promise.reject(res.status)))
      .then((data: Health) => setState({ kind: 'ok', data }))
      .catch(() => setState({ kind: 'error' }))
  }, [])

  const dot =
    state.kind === 'ok'
      ? 'bg-emerald-400'
      : state.kind === 'error'
        ? 'bg-rose-500'
        : 'bg-slate-500 animate-pulse'

  const label =
    state.kind === 'ok'
      ? `Backend online · v${state.data.version} · cache ${state.data.cache}`
      : state.kind === 'error'
        ? 'Backend unreachable. Is the API running?'
        : 'Checking backend…'

  return (
    <div className="inline-flex items-center gap-2 rounded-full border border-court-700 bg-court-900 px-3 py-1 text-xs text-slate-400">
      <span className={`h-2 w-2 rounded-full ${dot}`} />
      {label}
    </div>
  )
}

const upcoming = [
  {
    title: 'Player predictions',
    body: 'Projected points, rebounds, assists and more for every player in tonight’s games.',
  },
  {
    title: 'Why, not just what',
    body: 'Each projection comes with the factors behind it: matchup, form, minutes, rest.',
  },
  {
    title: 'Cached & fast',
    body: 'Stats are pulled once and cached locally in SQLite.',
  },
]

export default function App() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b border-court-800">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <span className="font-semibold tracking-tight text-slate-100">
            NBA <span className="text-accent-400">Stat</span> Analysis
          </span>
          <BackendStatus />
        </div>
      </header>

      <main className="mx-auto w-full max-w-5xl flex-1 px-6 py-20">
        <h1 className="text-4xl font-bold tracking-tight text-slate-50 sm:text-5xl">
          NBA Stat Analysis
        </h1>
        <p className="mt-4 max-w-2xl text-lg text-slate-400">
          Game-by-game stat predictions for every NBA player, with the reasoning behind each one.
        </p>

        <div className="mt-14 grid gap-4 sm:grid-cols-3">
          {upcoming.map((item) => (
            <div key={item.title} className="rounded-xl border border-court-800 bg-court-900 p-5">
              <h2 className="text-sm font-semibold text-slate-100">{item.title}</h2>
              <p className="mt-2 text-sm leading-relaxed text-slate-400">{item.body}</p>
            </div>
          ))}
        </div>

        <p className="mt-10 text-xs uppercase tracking-widest text-slate-600">Coming soon</p>
      </main>

      <footer className="border-t border-court-800 py-6 text-center text-xs text-slate-600">
        Placeholder build · Section 1
      </footer>
    </div>
  )
}
