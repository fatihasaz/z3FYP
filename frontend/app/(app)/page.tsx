'use client'

import { useEffect, useRef, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { listRuns, listAgents, type Run, type Agent } from '@/lib/api'
import StatusBadge from '@/components/ui/StatusBadge'
import {
  CheckCircle2, XCircle, AlertTriangle, Play, ArrowRight,
  X, TrendingUp, Activity, ShieldCheck, ShieldAlert, Zap,
  ExternalLink, Clock, ChevronRight,
} from 'lucide-react'
import clsx from 'clsx'

// ── Animated counter ───────────────────────────────────────────
function useCountUp(target: number, duration = 800) {
  const [count, setCount] = useState(0)
  const rafRef = useRef<number | null>(null)
  const startRef = useRef<number | null>(null)

  useEffect(() => {
    if (target === 0) { setCount(0); return }
    startRef.current = null
    const step = (ts: number) => {
      if (!startRef.current) startRef.current = ts
      const progress = Math.min((ts - startRef.current) / duration, 1)
      const ease = 1 - Math.pow(1 - progress, 3)
      setCount(Math.round(ease * target))
      if (progress < 1) rafRef.current = requestAnimationFrame(step)
    }
    rafRef.current = requestAnimationFrame(step)
    return () => { if (rafRef.current) cancelAnimationFrame(rafRef.current) }
  }, [target, duration])

  return count
}

// ── Stat card ──────────────────────────────────────────────────
type CardType = 'runs' | 'verified' | 'violations' | 'errors'

const CARD_META: Record<CardType, {
  label: string
  accent: string
  glow: string
  border: string
  icon: React.ElementType
  iconColor: string
  bg: string
}> = {
  runs: {
    label: 'Total Runs',
    accent: 'text-text-primary',
    glow: 'hover:shadow-[0_0_20px_rgba(255,255,255,0.06)]',
    border: 'hover:border-border-subtle',
    icon: Activity,
    iconColor: 'text-text-muted',
    bg: 'group-hover:bg-white/5',
  },
  verified: {
    label: 'Verified',
    accent: 'text-status-complete',
    glow: 'hover:shadow-[0_0_24px_rgba(34,197,94,0.15)]',
    border: 'hover:border-status-complete/40',
    icon: ShieldCheck,
    iconColor: 'text-status-complete',
    bg: 'group-hover:bg-status-complete/5',
  },
  violations: {
    label: 'Violations',
    accent: 'text-severity-critical',
    glow: 'hover:shadow-[0_0_24px_rgba(239,68,68,0.15)]',
    border: 'hover:border-severity-critical/40',
    icon: ShieldAlert,
    iconColor: 'text-severity-critical',
    bg: 'group-hover:bg-severity-critical/5',
  },
  errors: {
    label: 'Errors',
    accent: 'text-status-analyzing',
    glow: 'hover:shadow-[0_0_24px_rgba(234,179,8,0.15)]',
    border: 'hover:border-status-analyzing/40',
    icon: Zap,
    iconColor: 'text-status-analyzing',
    bg: 'group-hover:bg-status-analyzing/5',
  },
}

function StatCard({
  type, value, active, onClick,
}: {
  type: CardType
  value: number
  active: boolean
  onClick: () => void
}) {
  const meta = CARD_META[type]
  const Icon = meta.icon
  const animated = useCountUp(value)

  return (
    <button
      onClick={onClick}
      className={clsx(
        'group card text-left flex flex-col gap-3 cursor-pointer transition-all duration-200',
        meta.glow, meta.border,
        active && 'ring-1',
        active && type === 'runs'       && 'ring-white/20 border-white/20',
        active && type === 'verified'   && 'ring-status-complete/40 border-status-complete/40 shadow-[0_0_24px_rgba(34,197,94,0.15)]',
        active && type === 'violations' && 'ring-severity-critical/40 border-severity-critical/40 shadow-[0_0_24px_rgba(239,68,68,0.15)]',
        active && type === 'errors'     && 'ring-status-analyzing/40 border-status-analyzing/40 shadow-[0_0_24px_rgba(234,179,8,0.15)]',
      )}
    >
      <div className="flex items-center justify-between">
        <p className="section-label">{meta.label}</p>
        <Icon size={15} className={clsx(meta.iconColor, 'opacity-60 group-hover:opacity-100 transition-opacity')} />
      </div>
      <p className={clsx('text-4xl font-bold tabular-nums', meta.accent)}>{animated}</p>
      <div className={clsx(
        'flex items-center gap-1 text-xs text-text-muted transition-colors',
        active ? 'text-accent-cyan' : 'group-hover:text-text-secondary',
      )}>
        <span>View details</span>
        <ChevronRight size={11} className={clsx('transition-transform', active && 'rotate-90')} />
      </div>
    </button>
  )
}

// ── Mini bar: shows proportion of verified / violations / errors within a run ──
function MiniBar({ run }: { run: Run }) {
  const total = run.total_verifications || 1
  const vPct  = (run.verified_count  / total) * 100
  const xPct  = (run.violated_count  / total) * 100
  const ePct  = (run.error_count     / total) * 100

  return (
    <div className="h-1.5 w-full rounded-full bg-bg-elevated overflow-hidden flex">
      <div style={{ width: `${vPct}%` }} className="bg-status-complete h-full" />
      <div style={{ width: `${xPct}%` }} className="bg-severity-critical h-full" />
      <div style={{ width: `${ePct}%` }} className="bg-status-analyzing h-full" />
    </div>
  )
}

// ── Drawer content per type ────────────────────────────────────
function DrawerRows({ type, runs }: { type: CardType; runs: Run[] }) {
  const router = useRouter()

  const filtered = (() => {
    switch (type) {
      case 'runs':       return [...runs].sort((a, b) => new Date(b.started_at).getTime() - new Date(a.started_at).getTime())
      case 'verified':   return [...runs].filter(r => r.verified_count > 0).sort((a, b) => b.verified_count - a.verified_count)
      case 'violations': return [...runs].filter(r => r.violated_count > 0).sort((a, b) => b.violated_count - a.violated_count)
      case 'errors':     return [...runs].filter(r => r.error_count     > 0).sort((a, b) => b.error_count   - a.error_count)
    }
  })()

  if (filtered.length === 0) {
    return (
      <div className="flex flex-col items-center gap-3 py-16 text-center">
        <CheckCircle2 size={36} className="text-status-complete opacity-60" />
        <p className="text-text-secondary font-medium text-sm">Nothing to show</p>
        <p className="text-text-muted text-xs">No runs match this filter yet.</p>
      </div>
    )
  }

  return (
    <div className="space-y-2">
      {filtered.map(run => {
        const highlight =
          type === 'verified'   ? run.verified_count :
          type === 'violations' ? run.violated_count :
          type === 'errors'     ? run.error_count    : null

        const highlightColor =
          type === 'verified'   ? 'text-status-complete bg-status-complete/10' :
          type === 'violations' ? 'text-severity-critical bg-severity-critical/10' :
          type === 'errors'     ? 'text-status-analyzing bg-status-analyzing/10' : ''

        return (
          <button
            key={run.id}
            onClick={() => router.push(`/results?run=${run.id}`)}
            className="w-full text-left rounded-card border border-border-subtle bg-bg-elevated hover:border-accent-cyan/30 hover:bg-accent-cyan/5 transition-all duration-150 p-3 space-y-2 group/row"
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 min-w-0">
                <span className="font-mono text-2xs text-text-muted shrink-0">{run.id.slice(0, 8)}…</span>
                <StatusBadge status={run.status as any} />
              </div>
              <div className="flex items-center gap-2 shrink-0">
                {highlight !== null && (
                  <span className={clsx('text-xs font-bold px-2 py-0.5 rounded-badge tabular-nums', highlightColor)}>
                    {highlight}
                  </span>
                )}
                <ExternalLink size={11} className="text-text-muted opacity-0 group-hover/row:opacity-100 transition-opacity" />
              </div>
            </div>

            {/* Mini counts row */}
            <div className="flex items-center gap-3 text-2xs text-text-muted">
              <span className="flex items-center gap-1">
                <CheckCircle2 size={10} className="text-status-complete" />
                {run.verified_count}
              </span>
              <span className="flex items-center gap-1">
                <XCircle size={10} className="text-severity-critical" />
                {run.violated_count}
              </span>
              <span className="flex items-center gap-1">
                <AlertTriangle size={10} className="text-status-analyzing" />
                {run.error_count}
              </span>
              <span className="flex items-center gap-1 ml-auto">
                <Clock size={10} />
                {new Date(run.started_at).toLocaleString(undefined, {
                  month: 'short', day: 'numeric',
                  hour: '2-digit', minute: '2-digit',
                })}
              </span>
            </div>

            {/* Progress bar */}
            <MiniBar run={run} />
          </button>
        )
      })}
    </div>
  )
}

// ── Detail Drawer ──────────────────────────────────────────────
function DetailDrawer({
  type, runs, onClose,
}: {
  type: CardType | null
  runs: Run[]
  onClose: () => void
}) {
  const show = type !== null
  const meta = type ? CARD_META[type] : null
  const Icon = meta?.icon ?? Activity

  const total =
    type === 'runs'       ? runs.length :
    type === 'verified'   ? runs.reduce((s, r) => s + r.verified_count,  0) :
    type === 'violations' ? runs.reduce((s, r) => s + r.violated_count,  0) :
    type === 'errors'     ? runs.reduce((s, r) => s + r.error_count,     0) : 0

  const subtitle: Record<CardType, string> = {
    runs:       'All verification pipeline runs',
    verified:   'Properties formally proven correct',
    violations: 'Properties with counterexamples found',
    errors:     'Runs that encountered execution errors',
  }

  return (
    <>
      {/* Backdrop */}
      <div
        onClick={onClose}
        className={clsx(
          'fixed inset-0 z-30 bg-black/40 backdrop-blur-sm transition-opacity duration-300',
          show ? 'opacity-100 pointer-events-auto' : 'opacity-0 pointer-events-none',
        )}
      />

      {/* Panel */}
      <div className={clsx(
        'fixed top-0 right-0 h-full z-40 flex flex-col bg-bg-elevated border-l border-border-subtle',
        'shadow-2xl transition-transform duration-300 ease-out',
        'w-[420px]',
        show ? 'translate-x-0' : 'translate-x-full',
      )}>
        {/* Header */}
        <div className="shrink-0 px-5 py-4 border-b border-border-subtle flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            {meta && <Icon size={18} className={meta.iconColor} />}
            <div>
              <h2 className="text-base font-bold text-text-primary">{meta?.label}</h2>
              {type && <p className="text-xs text-text-muted mt-0.5">{subtitle[type]}</p>}
            </div>
          </div>
          <button
            onClick={onClose}
            className="text-text-muted hover:text-text-primary transition-colors p-1 rounded hover:bg-white/5"
          >
            <X size={16} />
          </button>
        </div>

        {/* Summary pill */}
        {type && (
          <div className="shrink-0 px-5 py-3 border-b border-border-subtle flex items-center gap-2">
            <span className={clsx(
              'text-3xl font-bold tabular-nums',
              meta?.accent,
            )}>
              {total}
            </span>
            <span className="text-xs text-text-muted leading-tight">
              total<br />{type === 'runs' ? 'runs' : type === 'verified' ? 'verifications' : type}
            </span>
            <div className="ml-auto">
              <Link
                href={type === 'runs' ? '/results' : `/results`}
                className="flex items-center gap-1.5 text-xs text-accent-cyan hover:text-accent-cyan/80 transition-colors"
              >
                Open Results
                <ArrowRight size={11} />
              </Link>
            </div>
          </div>
        )}

        {/* Scrollable content */}
        <div className="flex-1 overflow-y-auto p-5">
          {type && <DrawerRows type={type} runs={runs} />}
        </div>

        {/* Footer */}
        <div className="shrink-0 px-5 py-3 border-t border-border-subtle">
          <Link href="/results" className="btn-primary w-full text-sm py-2">
            <TrendingUp size={14} /> View Full Results Explorer
          </Link>
        </div>
      </div>
    </>
  )
}

// ── Dashboard ──────────────────────────────────────────────────
export default function Dashboard() {
  const [runs,    setRuns]    = useState<Run[]>([])
  const [agents,  setAgents]  = useState<Agent[]>([])
  const [loading, setLoading] = useState(true)
  const [apiError, setApiError] = useState<string | null>(null)
  const [drawer,  setDrawer]  = useState<CardType | null>(null)

  useEffect(() => {
    Promise.all([listRuns(), listAgents()])
      .then(([r, a]) => { setRuns(r.runs); setAgents(a.agents) })
      .catch(err => {
        const msg: string = err?.message ?? String(err)
        setApiError(
          msg.includes('500') || msg.includes('ECONNREFUSED')
            ? 'Cannot reach the backend. Start the FastAPI server: uvicorn api.server:app --reload --port 8000'
            : msg,
        )
      })
      .finally(() => setLoading(false))
  }, [])

  const totals = runs.reduce(
    (acc, r) => ({
      verified:  acc.verified  + (r.verified_count  ?? 0),
      violated:  acc.violated  + (r.violated_count  ?? 0),
      errors:    acc.errors    + (r.error_count     ?? 0),
    }),
    { verified: 0, violated: 0, errors: 0 },
  )

  const toggleDrawer = (type: CardType) =>
    setDrawer(prev => prev === type ? null : type)

  return (
    <>
      <div className="p-8 space-y-8 max-w-6xl mx-auto">

        {/* Header */}
        <div>
          <h1 className="text-4xl font-bold text-text-primary">Dashboard</h1>
          <p className="mt-1 text-md text-text-secondary">
            Formal verification overview — Z3 + Groq multi-agent system
          </p>
        </div>

        {/* Backend offline banner */}
        {apiError && (
          <div className="flex items-start gap-3 rounded border border-status-analyzing/40 bg-status-analyzing/10 px-4 py-3">
            <AlertTriangle size={16} className="text-status-analyzing shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-semibold text-status-analyzing">Backend Unreachable</p>
              <p className="text-xs text-text-muted mt-0.5 font-mono">{apiError}</p>
            </div>
          </div>
        )}

        {/* Stat cards */}
        <div className="grid grid-cols-4 gap-4">
          <StatCard type="runs"       value={runs.length}     active={drawer === 'runs'}       onClick={() => toggleDrawer('runs')}       />
          <StatCard type="verified"   value={totals.verified} active={drawer === 'verified'}   onClick={() => toggleDrawer('verified')}   />
          <StatCard type="violations" value={totals.violated} active={drawer === 'violations'} onClick={() => toggleDrawer('violations')} />
          <StatCard type="errors"     value={totals.errors}   active={drawer === 'errors'}     onClick={() => toggleDrawer('errors')}     />
        </div>

        <div className="grid grid-cols-3 gap-6">
          {/* Recent runs table */}
          <div className="col-span-2 card">
            <div className="flex items-center justify-between mb-4">
              <p className="section-label">Recent Runs</p>
              <Link href="/solver" className="btn-outline text-2xs py-1 px-3">
                + New Run
              </Link>
            </div>

            {loading ? (
              <p className="text-text-muted text-sm">Loading…</p>
            ) : runs.length === 0 ? (
              <div className="py-8 text-center">
                <p className="text-text-muted mb-4">No verification runs yet.</p>
                <Link href="/solver" className="btn-primary inline-flex w-auto px-6">
                  <Play size={14} /> Start First Verification
                </Link>
              </div>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border-subtle text-text-muted text-xs uppercase tracking-widest">
                    <th className="pb-2 text-left font-semibold">Run ID</th>
                    <th className="pb-2 text-left font-semibold">Status</th>
                    <th className="pb-2 text-right font-semibold">✓</th>
                    <th className="pb-2 text-right font-semibold">✗</th>
                    <th className="pb-2 text-left font-semibold pl-4">Started</th>
                    <th className="pb-2 text-right font-semibold"></th>
                  </tr>
                </thead>
                <tbody>
                  {runs.slice(0, 8).map(run => (
                    <tr
                      key={run.id}
                      className="border-b border-border-subtle/50 hover:bg-white/[0.02] transition-colors group/row"
                    >
                      <td className="py-2.5 font-mono text-2xs text-text-muted">
                        {run.id.slice(0, 8)}…
                      </td>
                      <td className="py-2.5">
                        <StatusBadge status={run.status as any} />
                      </td>
                      <td className="py-2.5 text-right text-status-complete font-mono text-xs">
                        {run.verified_count ?? 0}
                      </td>
                      <td className="py-2.5 text-right text-severity-critical font-mono text-xs">
                        {run.violated_count ?? 0}
                      </td>
                      <td className="py-2.5 pl-4 text-text-muted text-xs">
                        {new Date(run.started_at).toLocaleString()}
                      </td>
                      <td className="py-2.5 text-right">
                        <Link
                          href={`/results?run=${run.id}`}
                          className="opacity-0 group-hover/row:opacity-100 transition-opacity inline-flex items-center gap-1 text-2xs text-accent-cyan hover:text-accent-cyan/80"
                        >
                          View <ExternalLink size={10} />
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          {/* Agent status panel */}
          <div className="card">
            <p className="section-label mb-4">Agent Status</p>
            <div className="space-y-2">
              {loading ? (
                <p className="text-text-muted text-sm">Loading…</p>
              ) : agents.map(agent => (
                <div
                  key={agent.id}
                  className="flex items-center justify-between py-1.5 border-b border-border-subtle/50 last:border-0"
                >
                  <div>
                    <p className="text-base text-text-primary font-medium">{agent.name}</p>
                    <p className="text-xs text-text-muted">Agent {agent.agent_order}</p>
                  </div>
                  <StatusBadge status={agent.status as any} />
                </div>
              ))}
            </div>
            <Link href="/solver" className="btn-primary w-full mt-4">
              Run Pipeline
            </Link>
          </div>
        </div>

        {/* Quick start */}
        <div className="card border-l-4 border-l-accent-cyan">
          <p className="section-label mb-2">Quick Start</p>
          <p className="text-text-secondary mb-4">
            Upload a Python file to generate formal Z3 verification proofs using the multi-agent pipeline.
          </p>
          <div className="flex gap-3">
            <Link href="/solver" className="btn-primary">
              <Play size={14} /> Upload &amp; Verify
            </Link>
            <a href="http://localhost:8000/docs" target="_blank" rel="noreferrer" className="btn-outline">
              API Docs
            </a>
          </div>
        </div>
      </div>

      {/* Slide-in drawer */}
      <DetailDrawer type={drawer} runs={runs} onClose={() => setDrawer(null)} />
    </>
  )
}
