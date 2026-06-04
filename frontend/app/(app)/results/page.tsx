'use client'

import { Suspense, useEffect, useState } from 'react'
import { useSearchParams } from 'next/navigation'
import { listRuns, getResults, type Run } from '@/lib/api'
import {
  ShieldAlert, CheckCircle2, XCircle, AlertTriangle,
  ChevronDown, ChevronUp, FileSearch, Lightbulb, RefreshCw,
} from 'lucide-react'
import clsx from 'clsx'

// ── Types ──────────────────────────────────────────────────────
interface ExecResult {
  id: string
  verification_name: string
  success: boolean
  verification_passed: boolean | null
  result_type: 'sat' | 'unsat' | 'error' | 'unknown'
  output: string
  error_message: string | null
  counterexample: { raw: string } | null
  execution_time_ms: number
}

interface Suggestion {
  category: string
  severity: string
  issue: string
  suggestion: string
}

interface PriorityIssue {
  priority: number
  type: string
  description: string
  action: string
  counterexample?: string
}

interface RunResults {
  run: Run
  execution_results: ExecResult[]
  feedback: {
    priority_issues: PriorityIssue[]
    improvement_suggestions: Suggestion[]
    violated_properties: { name: string; counterexample?: string; output?: string }[]
  } | null
}

// ── Bug card ───────────────────────────────────────────────────
function BugCard({ result }: { result: ExecResult }) {
  const [open, setOpen] = useState(false)
  const isViolation = result.result_type === 'sat'
  const isError     = result.result_type === 'error'

  return (
    <div className={clsx(
      'rounded-card border p-4 space-y-3 transition-all',
      isViolation ? 'border-severity-critical/50 bg-severity-critical/5' :
      isError     ? 'border-status-analyzing/40 bg-status-analyzing/5' :
                    'border-status-complete/30 bg-status-complete/5'
    )}>
      {/* Header */}
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2 min-w-0">
          {isViolation ? <XCircle size={16} className="text-severity-critical shrink-0" /> :
           isError     ? <AlertTriangle size={16} className="text-status-analyzing shrink-0" /> :
                         <CheckCircle2 size={16} className="text-status-complete shrink-0" />}
          <span className="font-mono text-sm font-semibold text-text-primary truncate">
            {result.verification_name}
          </span>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <span className="text-2xs text-text-muted font-mono">
            {result.execution_time_ms}ms
          </span>
          <span className={clsx(
            'text-2xs font-bold uppercase tracking-widest px-2 py-0.5 rounded-badge',
            isViolation ? 'bg-severity-critical/20 text-severity-critical' :
            isError     ? 'bg-status-analyzing/20 text-status-analyzing' :
                          'bg-status-complete/20 text-status-complete'
          )}>
            {isViolation ? 'VIOLATION' : isError ? 'ERROR' : 'VERIFIED'}
          </span>
        </div>
      </div>

      {/* Error message */}
      {result.error_message && (
        <div className="rounded border border-severity-critical/20 bg-black/20 px-3 py-2">
          <p className="text-2xs text-text-muted uppercase tracking-widest mb-1">Error</p>
          <pre className="text-xs text-severity-critical font-mono whitespace-pre-wrap leading-relaxed">
            {result.error_message.slice(0, 300)}{result.error_message.length > 300 ? '…' : ''}
          </pre>
        </div>
      )}

      {/* Output for violations */}
      {isViolation && result.output && (
        <div className="rounded border border-severity-critical/20 bg-black/20 px-3 py-2">
          <p className="text-2xs text-text-muted uppercase tracking-widest mb-1">Z3 Output</p>
          <pre className="text-xs text-text-secondary font-mono whitespace-pre-wrap leading-relaxed max-h-28 overflow-y-auto">
            {result.output.slice(0, 500)}
          </pre>
        </div>
      )}

      {/* Counterexample (expandable) */}
      {result.counterexample?.raw && (
        <div>
          <button
            onClick={() => setOpen(o => !o)}
            className="flex items-center gap-1.5 text-xs text-severity-critical/80 hover:text-severity-critical transition-colors"
          >
            {open ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
            {open ? 'Hide' : 'Show'} counterexample
          </button>
          {open && (
            <pre className="mt-2 text-xs font-mono text-severity-critical bg-black/30 rounded px-3 py-2 overflow-x-auto whitespace-pre-wrap border border-severity-critical/20">
              {result.counterexample.raw}
            </pre>
          )}
        </div>
      )}
    </div>
  )
}

// ── Fix card ───────────────────────────────────────────────────
function FixCard({ issue, index }: { issue: PriorityIssue; index: number }) {
  const color =
    issue.priority <= 1 ? 'text-severity-critical border-severity-critical/30 bg-severity-critical/5' :
    issue.priority === 2 ? 'text-status-analyzing border-status-analyzing/30 bg-status-analyzing/5' :
                           'text-accent-cyan border-accent-cyan/20 bg-accent-cyan/5'

  return (
    <div className={clsx('rounded-card border p-4 space-y-2', color)}>
      <div className="flex items-center gap-2">
        <span className="text-2xs font-bold font-mono opacity-60">#{index + 1}</span>
        <span className="text-2xs font-bold uppercase tracking-widest opacity-80">
          {issue.type.replace(/_/g, ' ')}
        </span>
      </div>
      <p className="text-sm text-text-primary leading-relaxed">{issue.description}</p>
      <div className="flex items-start gap-2 pt-1">
        <Lightbulb size={13} className="shrink-0 mt-0.5 text-accent-cyan" />
        <p className="text-xs text-accent-cyan leading-relaxed">{issue.action}</p>
      </div>
    </div>
  )
}

// ── Suggestion card ────────────────────────────────────────────
function SuggestionCard({ s }: { s: Suggestion }) {
  return (
    <div className="border-b border-border-subtle/50 pb-4 last:border-0 last:pb-0 space-y-1.5">
      <div className="flex items-center gap-2">
        <span className={clsx(
          'text-2xs font-bold uppercase tracking-widest px-2 py-0.5 rounded-badge',
          s.severity === 'critical' ? 'bg-severity-critical/20 text-severity-critical' :
          s.severity === 'high'     ? 'bg-status-analyzing/20 text-status-analyzing' :
          s.severity === 'medium'   ? 'bg-accent-cyan/10 text-accent-cyan' :
                                      'bg-border-subtle text-text-muted'
        )}>
          {s.severity}
        </span>
        <span className="text-xs text-text-muted">{s.category}</span>
      </div>
      <p className="text-sm text-text-primary">{s.issue}</p>
      <p className="text-xs text-accent-cyan leading-relaxed">→ {s.suggestion}</p>
    </div>
  )
}

// ── Main page ──────────────────────────────────────────────────
function ResultsPageInner() {
  const searchParams = useSearchParams()
  const [runs,    setRuns]    = useState<Run[]>([])
  const [runId,   setRunId]   = useState<string | null>(null)
  const [results, setResults] = useState<RunResults | null>(null)
  const [loading, setLoading] = useState(false)
  const [tab,     setTab]     = useState<'bugs' | 'fixes' | 'verified'>('bugs')

  // Load runs on mount
  useEffect(() => {
    listRuns()
      .then(r => {
        setRuns(r.runs)
        // Prefer ?run= param from dashboard drawer, then latest completed
        const paramId = searchParams.get('run')
        const found   = paramId ? r.runs.find(x => x.id === paramId) : null
        const latest  = found ?? r.runs.find(x => x.status === 'complete') ?? r.runs[0]
        if (latest) setRunId(latest.id)
      })
      .catch(console.error)
  }, [])

  // Load results when run changes
  useEffect(() => {
    if (!runId) return
    setResults(null)
    setLoading(true)
    getResults(runId)
      .then(r => { setResults(r); setTab('bugs') })
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [runId])

  const execResults  = results?.execution_results ?? []
  const bugs         = execResults.filter(r => r.result_type === 'sat' || r.result_type === 'error')
  const verified     = execResults.filter(r => r.result_type === 'unsat')
  const fixes        = results?.feedback?.priority_issues ?? []
  const suggestions  = results?.feedback?.improvement_suggestions ?? []
  const run          = results?.run

  const tabItems = [
    { key: 'bugs',    label: 'Bugs',             count: bugs.length,    icon: XCircle },
    { key: 'fixes',   label: 'Fixes & Solutions', count: fixes.length + suggestions.length, icon: Lightbulb },
    { key: 'verified',label: 'Verified',          count: verified.length, icon: CheckCircle2 },
  ] as const

  return (
    <div className="flex flex-col h-full overflow-hidden">

      {/* ── Top bar ─────────────────────────────────────────── */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-border-subtle shrink-0">
        <div className="flex items-center gap-3">
          <ShieldAlert size={20} className="text-severity-critical" />
          <div>
            <h1 className="text-lg font-bold text-text-primary">Bugs &amp; Fixes</h1>
            <p className="text-xs text-text-muted">Formal verification results</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {/* Run selector */}
          <select
            value={runId ?? ''}
            onChange={e => setRunId(e.target.value || null)}
            className="rounded border border-border-subtle bg-bg-elevated px-3 py-2 text-sm text-text-primary focus:outline-none focus:border-accent-cyan min-w-[220px]"
          >
            <option value="">Select a run…</option>
            {runs.map(r => (
              <option key={r.id} value={r.id}>
                {r.id.slice(0, 8)}… — {r.status} — {new Date(r.started_at).toLocaleString()}
              </option>
            ))}
          </select>

          <button
            onClick={() => listRuns().then(r => setRuns(r.runs)).catch(console.error)}
            className="btn-outline p-2"
            title="Refresh runs"
          >
            <RefreshCw size={14} />
          </button>
        </div>
      </div>

      {/* ── No run selected ─────────────────────────────────── */}
      {!runId && (
        <div className="flex-1 flex flex-col items-center justify-center gap-3 text-center p-8">
          <FileSearch size={48} className="text-text-muted" />
          <p className="text-text-secondary text-lg font-medium">No run selected</p>
          <p className="text-text-muted text-sm max-w-xs">
            Upload a Python file in the Verification page to run analysis, then select a run above.
          </p>
        </div>
      )}

      {/* ── Loading ──────────────────────────────────────────── */}
      {runId && loading && (
        <div className="flex-1 flex items-center justify-center gap-3">
          <div className="h-5 w-5 rounded-full border-2 border-accent-cyan border-t-transparent animate-spin" />
          <p className="text-text-secondary text-sm">Loading results…</p>
        </div>
      )}

      {/* ── Results ──────────────────────────────────────────── */}
      {results && !loading && (
        <div className="flex-1 flex flex-col overflow-hidden">

          {/* Stats bar */}
          <div className="flex items-center gap-6 px-6 py-3 border-b border-border-subtle bg-bg-elevated shrink-0">
            <div className="flex items-center gap-2">
              <span className="text-xs text-text-muted">Status:</span>
              <span className={clsx(
                'text-xs font-bold uppercase tracking-widest',
                run?.status === 'complete' ? 'text-status-complete' :
                run?.status === 'failed'   ? 'text-severity-critical' : 'text-status-analyzing'
              )}>
                {run?.status}
              </span>
            </div>
            <div className="h-4 w-px bg-border-subtle" />
            <div className="flex items-center gap-1.5">
              <XCircle size={13} className="text-severity-critical" />
              <span className="text-sm font-bold text-severity-critical">{bugs.filter(b => b.result_type === 'sat').length}</span>
              <span className="text-xs text-text-muted">violations</span>
            </div>
            <div className="flex items-center gap-1.5">
              <AlertTriangle size={13} className="text-status-analyzing" />
              <span className="text-sm font-bold text-status-analyzing">{bugs.filter(b => b.result_type === 'error').length}</span>
              <span className="text-xs text-text-muted">errors</span>
            </div>
            <div className="flex items-center gap-1.5">
              <CheckCircle2 size={13} className="text-status-complete" />
              <span className="text-sm font-bold text-status-complete">{verified.length}</span>
              <span className="text-xs text-text-muted">verified</span>
            </div>
            <div className="flex items-center gap-1.5">
              <Lightbulb size={13} className="text-accent-cyan" />
              <span className="text-sm font-bold text-accent-cyan">{fixes.length + suggestions.length}</span>
              <span className="text-xs text-text-muted">suggestions</span>
            </div>
          </div>

          {/* Tabs */}
          <div className="flex border-b border-border-subtle shrink-0 px-6">
            {tabItems.map(({ key, label, count, icon: Icon }) => (
              <button
                key={key}
                onClick={() => setTab(key)}
                className={clsx(
                  'flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors -mb-px',
                  tab === key
                    ? 'border-accent-cyan text-text-primary'
                    : 'border-transparent text-text-muted hover:text-text-secondary'
                )}
              >
                <Icon size={14} className={
                  key === 'bugs'     ? (tab === key ? 'text-severity-critical' : 'text-text-muted') :
                  key === 'verified' ? (tab === key ? 'text-status-complete'   : 'text-text-muted') :
                                       (tab === key ? 'text-accent-cyan'       : 'text-text-muted')
                } />
                {label}
                {count > 0 && (
                  <span className={clsx(
                    'text-2xs font-bold px-1.5 py-0.5 rounded-badge',
                    key === 'bugs'     ? 'bg-severity-critical/20 text-severity-critical' :
                    key === 'verified' ? 'bg-status-complete/20 text-status-complete' :
                                         'bg-accent-cyan/20 text-accent-cyan'
                  )}>
                    {count}
                  </span>
                )}
              </button>
            ))}
          </div>

          {/* Tab content */}
          <div className="flex-1 overflow-y-auto p-6">

            {/* BUGS tab */}
            {tab === 'bugs' && (
              <div className="space-y-4 max-w-3xl">
                {bugs.length === 0 ? (
                  <div className="flex flex-col items-center gap-3 py-16 text-center">
                    <CheckCircle2 size={40} className="text-status-complete" />
                    <p className="text-text-secondary font-medium">No bugs found</p>
                    <p className="text-text-muted text-sm">All properties verified successfully.</p>
                  </div>
                ) : (
                  bugs.map(r => <BugCard key={r.id} result={r} />)
                )}
              </div>
            )}

            {/* FIXES tab */}
            {tab === 'fixes' && (
              <div className="space-y-6 max-w-3xl">
                {fixes.length === 0 && suggestions.length === 0 ? (
                  <p className="text-text-muted text-sm py-8 text-center">No suggestions available.</p>
                ) : (
                  <>
                    {fixes.length > 0 && (
                      <div className="space-y-3">
                        <p className="section-label">Priority Issues &amp; Actions</p>
                        {fixes.map((f, i) => <FixCard key={i} issue={f} index={i} />)}
                      </div>
                    )}

                    {suggestions.length > 0 && (
                      <div className="card space-y-4">
                        <p className="section-label">Improvement Suggestions</p>
                        {suggestions.map((s, i) => <SuggestionCard key={i} s={s} />)}
                      </div>
                    )}
                  </>
                )}
              </div>
            )}

            {/* VERIFIED tab */}
            {tab === 'verified' && (
              <div className="space-y-4 max-w-3xl">
                {verified.length === 0 ? (
                  <p className="text-text-muted text-sm py-8 text-center">No verified properties yet.</p>
                ) : (
                  verified.map(r => <BugCard key={r.id} result={r} />)
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default function ResultsPage() {
  return (
    <Suspense fallback={<div className="flex-1 flex items-center justify-center text-text-muted text-sm">Loading…</div>}>
      <ResultsPageInner />
    </Suspense>
  )
}
