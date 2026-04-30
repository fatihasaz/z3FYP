'use client'

import { useEffect, useState, Suspense } from 'react'
import { useSearchParams } from 'next/navigation'
import { listRuns, getResults, type Run } from '@/lib/api'
import StatusBadge from '@/components/ui/StatusBadge'
import clsx from 'clsx'

const AGENT_NODES = [
  { order: 1, name: 'Syntax Sage',         subtitle: 'AST Code Parser' },
  { order: 2, name: 'Logic Sentinel',       subtitle: 'Spec Extractor' },
  { order: 3, name: 'Vulnerability Hawk',   subtitle: 'Z3 Code Generator' },
  { order: 4, name: 'Flow Architect',       subtitle: 'Z3 Executor' },
  { order: 5, name: 'Compliance Guardian',  subtitle: 'Feedback Analyzer' },
  { order: 6, name: 'Doc Specialist',       subtitle: 'Report Generator' },
]

export default function NodesPage() {
  return (
    <Suspense>
      <NodesContent />
    </Suspense>
  )
}

function NodesContent() {
  const searchParams = useSearchParams()
  const [runs,    setRuns]    = useState<Run[]>([])
  const [selected, setSelected] = useState<string | null>(searchParams.get('run'))
  const [results, setResults] = useState<any>(null)

  useEffect(() => {
    listRuns().then(r => setRuns(r.runs)).catch(console.error)
  }, [])

  useEffect(() => {
    if (!selected) return
    getResults(selected).then(setResults).catch(console.error)
  }, [selected])

  const run = runs.find(r => r.id === selected)

  return (
    <div className="flex h-full">
      {/* ── Canvas ─────────────────────────────────────────────── */}
      <div className="flex-1 p-8 overflow-y-auto">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-4xl font-bold text-text-primary">Agent Flow</h1>
            <p className="mt-1 text-md text-text-secondary">Agent node graph — select a run to inspect</p>
          </div>

          <select
            value={selected ?? ''}
            onChange={e => setSelected(e.target.value || null)}
            className="rounded border border-border-subtle bg-bg-elevated px-3 py-2 text-sm text-text-primary focus:outline-none focus:border-accent-cyan"
          >
            <option value="">Select a run…</option>
            {runs.map(r => (
              <option key={r.id} value={r.id}>
                {r.id.slice(0, 8)}… — {r.status} ({new Date(r.started_at).toLocaleDateString()})
              </option>
            ))}
          </select>
        </div>

        {/* Node graph */}
        <div className="flex flex-col items-center gap-0">
          {AGENT_NODES.map((node, i) => {
            const execResult = results?.execution_results?.find(
              (e: any) => e.verification_name?.toLowerCase().includes(node.name.toLowerCase().split(' ')[0])
            )
            const hasConflict = execResult?.success === false
            const verified    = execResult?.verification_passed === true

            return (
              <div key={node.order} className="flex flex-col items-center">
                {/* Node card */}
                <div className={clsx(
                  'relative w-56 rounded-card border p-4 transition-all',
                  hasConflict
                    ? 'border-severity-critical bg-severity-critical/5 shadow-red-glow animate-conflict-pulse'
                    : verified
                    ? 'border-status-complete/40 bg-bg-elevated'
                    : 'border-border-subtle bg-bg-elevated hover:border-accent-cyan/40'
                )}>
                  {hasConflict && (
                    <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                      <span className="bg-severity-critical text-white text-2xs font-bold uppercase px-2 py-0.5 rounded-badge tracking-widest">
                        CONFLICT DETECTED
                      </span>
                    </div>
                  )}

                  <p className="text-2xs text-text-muted font-mono uppercase tracking-widest mb-1">
                    NODE_0{node.order}
                  </p>
                  <div className="flex items-center justify-between">
                    <p className="text-base font-bold text-text-primary">{node.name}</p>
                    {hasConflict && <span className="text-status-analyzing">⚠</span>}
                    {verified    && <span className="text-status-complete">✓</span>}
                  </div>
                  <p className="text-xs text-text-muted mt-0.5">{node.subtitle}</p>

                  {/* Progress bar */}
                  <div className="mt-3 h-1 bg-border-subtle rounded-full overflow-hidden">
                    <div className={clsx(
                      'h-full rounded-full transition-all duration-500',
                      hasConflict ? 'bg-severity-critical w-full' :
                      verified    ? 'bg-status-complete w-full'   :
                      selected    ? 'bg-accent-cyan w-3/4'        : 'bg-border-subtle w-0'
                    )} />
                  </div>
                </div>

                {/* Connector line */}
                {i < AGENT_NODES.length - 1 && (
                  <div className="h-6 w-px bg-border-subtle" />
                )}
              </div>
            )
          })}
        </div>
      </div>

      {/* ── Logic Analysis Panel ────────────────────────────────── */}
      <aside className="w-80 shrink-0 border-l border-l-accent-cyan bg-bg-surface p-6 overflow-y-auto">
        <p className="section-label mb-4">Logic Analysis</p>

        {!selected ? (
          <p className="text-text-muted text-sm">Select a run to inspect results.</p>
        ) : !results ? (
          <p className="text-text-muted text-sm">Loading...</p>
        ) : (
          <div className="space-y-5">
            <div>
              <p className="text-2xs text-text-muted font-mono uppercase tracking-widest">
                RUN ID: {selected?.slice(0, 8)}…
              </p>
            </div>

            {/* Run status */}
            <div className="flex items-center gap-2">
              <StatusBadge status={(run?.status ?? 'idle') as any} />
              <span className="text-xs text-text-muted">
                {run?.total_verifications ?? 0} verifications
              </span>
            </div>

            {/* Execution results */}
            {results.execution_results?.length > 0 && (
              <div>
                <p className="section-label mb-2">Execution Results</p>
                <div className="space-y-2">
                  {results.execution_results.map((r: any) => (
                    <div key={r.id} className="code-block text-xs">
                      <div className="flex items-center justify-between mb-1">
                        <span className="font-bold text-text-primary">{r.verification_name}</span>
                        <span className={
                          r.result_type === 'unsat' ? 'text-status-complete' :
                          r.result_type === 'sat'   ? 'text-severity-critical' :
                                                      'text-status-analyzing'
                        }>
                          ⇒ {r.result_type ?? 'unknown'}
                        </span>
                      </div>
                      {r.error_message && (
                        <p className="text-severity-critical text-2xs mt-1 truncate">
                          {r.error_message.slice(0, 80)}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Feedback / suggestions */}
            {results.feedback?.priority_issues?.length > 0 && (
              <div>
                <p className="section-label mb-2">Priority Issues</p>
                <div className="space-y-2">
                  {results.feedback.priority_issues.slice(0, 3).map((issue: any, i: number) => (
                    <div key={i} className="rounded border border-status-analyzing/30 bg-status-analyzing/5 p-3 text-xs">
                      <p className="text-status-analyzing font-bold uppercase text-2xs mb-1">
                        Priority {issue.priority} — {issue.type}
                      </p>
                      <p className="text-text-secondary">{issue.description}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Report snippet */}
            {results.feedback?.improvement_suggestions?.length > 0 && (
              <div>
                <p className="section-label mb-2">Recommended Fix</p>
                <p className="text-text-secondary text-sm leading-relaxed">
                  {results.feedback.improvement_suggestions[0]?.suggestion}
                </p>
              </div>
            )}
          </div>
        )}
      </aside>
    </div>
  )
}
