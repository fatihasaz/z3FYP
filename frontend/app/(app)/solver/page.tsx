'use client'

import { useEffect, useMemo, useRef, useState } from 'react'
import {
  listAgents, uploadTargetFile, uploadTargetText, startRun,
  getResults, getReport, getFix, getRun, type Agent,
} from '@/lib/api'
import { useSSE } from '@/lib/useSSE'
import AgentListItem from '@/components/ui/AgentListItem'
import TerminalPanel from '@/components/ui/TerminalPanel'
import { Upload, Play, RotateCcw, ChevronDown, ChevronUp, AlertTriangle, CheckCircle2, XCircle, Download } from 'lucide-react'
import clsx from 'clsx'

const MAX_FILE_SIZE_MB = 50
const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

type Step = 'upload' | 'running' | 'done'

// ── Result types ───────────────────────────────────────────────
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

interface RunResults {
  run: any
  execution_results: ExecResult[]
  feedback: {
    priority_issues: { priority: number; type: string; description: string; action: string; counterexample?: string }[]
    improvement_suggestions: { category: string; severity: string; issue: string; suggestion: string }[]
  } | null
}

// ── Bug card ───────────────────────────────────────────────────
function BugCard({ result }: { result: ExecResult }) {
  const [open, setOpen] = useState(false)

  const isCritical = result.result_type === 'sat'
  const isError    = result.result_type === 'error'

  return (
    <div className={clsx(
      'rounded border p-4 space-y-2',
      isCritical ? 'border-severity-critical/50 bg-severity-critical/5' :
      isError    ? 'border-status-analyzing/50 bg-status-analyzing/5' :
                   'border-status-complete/40 bg-status-complete/5'
    )}>
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          {isCritical ? <XCircle size={15} className="text-severity-critical shrink-0" /> :
           isError    ? <AlertTriangle size={15} className="text-status-analyzing shrink-0" /> :
                        <CheckCircle2 size={15} className="text-status-complete shrink-0" />}
          <span className="font-mono text-sm font-semibold text-text-primary truncate">
            {result.verification_name}
          </span>
        </div>
        <span className={clsx(
          'text-2xs font-bold uppercase tracking-widest px-2 py-0.5 rounded-badge shrink-0',
          isCritical ? 'bg-severity-critical/20 text-severity-critical' :
          isError    ? 'bg-status-analyzing/20 text-status-analyzing' :
                       'bg-status-complete/20 text-status-complete'
        )}>
          {isCritical ? 'VIOLATION' : isError ? 'ERROR' : 'VERIFIED'}
        </span>
      </div>

      {/* Error message */}
      {result.error_message && (
        <p className="text-xs text-severity-critical font-mono bg-black/20 rounded px-3 py-2 leading-relaxed">
          {result.error_message.slice(0, 200)}{result.error_message.length > 200 ? '…' : ''}
        </p>
      )}

      {/* Counterexample */}
      {result.counterexample?.raw && (
        <div>
          <button
            onClick={() => setOpen(o => !o)}
            className="flex items-center gap-1 text-xs text-text-muted hover:text-text-secondary transition-colors"
          >
            {open ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
            Counterexample
          </button>
          {open && (
            <pre className="mt-2 text-xs font-mono text-severity-critical bg-black/30 rounded px-3 py-2 overflow-x-auto whitespace-pre-wrap">
              {result.counterexample.raw}
            </pre>
          )}
        </div>
      )}

      {/* Output snippet for violations */}
      {isCritical && result.output && !result.counterexample?.raw && (
        <pre className="text-xs font-mono text-text-secondary bg-black/20 rounded px-3 py-2 overflow-x-auto whitespace-pre-wrap max-h-32">
          {result.output.slice(0, 400)}
        </pre>
      )}

      <p className="text-2xs text-text-muted">
        {result.execution_time_ms}ms
      </p>
    </div>
  )
}

// ── Fix card ───────────────────────────────────────────────────
function FixCard({ issue }: { issue: { priority: number; type: string; description: string; action: string } }) {
  const icon = issue.priority <= 1 ? '🔴' : issue.priority === 2 ? '🟠' : '🟡'
  return (
    <div className="rounded border border-border-subtle bg-bg-elevated p-4 space-y-1">
      <div className="flex items-center gap-2">
        <span className="text-sm">{icon}</span>
        <span className="text-xs font-bold uppercase tracking-widest text-text-muted">
          {issue.type.replace(/_/g, ' ')}
        </span>
      </div>
      <p className="text-sm text-text-primary">{issue.description}</p>
      <p className="text-xs text-accent-cyan leading-relaxed">→ {issue.action}</p>
    </div>
  )
}

// ── Main page ──────────────────────────────────────────────────
export default function SolverPage() {
  const [agents,     setAgents]     = useState<Agent[]>([])
  const [activeAgent, setActiveAgent] = useState<number>(1)
  const [backendDown, setBackendDown] = useState(false)

  const [step,       setStep]       = useState<Step>('upload')
  const [file,       setFile]       = useState<File | null>(null)
  const [dragging,   setDragging]   = useState(false)
  const [code,       setCode]       = useState('')
  const [codeMode,   setCodeMode]   = useState<'file' | 'text'>('file')
  const [targetName, setTargetName] = useState('')
  const [iterations, setIterations] = useState(3)
  const [runId,      setRunId]      = useState<string | null>(null)
  const [error,      setError]      = useState<string | null>(null)
  const [results,    setResults]    = useState<RunResults | null>(null)
  const [loadingResults, setLoadingResults] = useState(false)
  const [downloading,    setDownloading]    = useState(false)
  const [downloadingFix, setDownloadingFix] = useState(false)
  const [fixError,       setFixError]       = useState<string | null>(null)
  const [isUploading,    setIsUploading]    = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)

  const resultsRef = useRef<HTMLDivElement>(null)

  const { events, status, clear } = useSSE(runId)

  // Fetch agent metadata (name / order / description) ONCE. We deliberately do NOT
  // poll this during a run: the /api/agents table is a global singleton that any
  // concurrent run overwrites, so live per-run status must come from the SSE stream
  // (see statusByOrder below), not from this shared table.
  useEffect(() => {
    listAgents()
      .then(r => { setAgents(r.agents); setBackendDown(false) })
      .catch(() => setBackendDown(true))
  }, [])

  // Derive each agent's status for THIS run from its own SSE events, so concurrent
  // runs can't clobber each other's badges. Replaying events in order means the last
  // event per agent wins (start → running, complete → complete, error → halted).
  const statusByOrder = useMemo(() => {
    const map: Record<number, Agent['status']> = {}
    for (const e of events) {
      const order = e.data?.agent
      if (typeof order !== 'number') continue
      if (e.type === 'agent_start') map[order] = 'running'
      else if (e.type === 'agent_complete') map[order] = 'complete'
      else if (e.type === 'agent_error') map[order] = 'halted'
    }
    return map
  }, [events])

  // Agents rendered in the sidebar: metadata from the one-time fetch, status from
  // the per-run SSE derivation (falling back to idle before/without a run).
  const displayAgents = useMemo(
    () => agents.map(a => ({ ...a, status: statusByOrder[a.agent_order] ?? 'idle' })),
    [agents, statusByOrder],
  )

  // Poll run status while running — fallback if SSE misses run_complete.
  // (Agent badges are driven by SSE, so we no longer poll the global agents table.)
  useEffect(() => {
    if (step !== 'running' || !runId) return
    const id = setInterval(() => {
      getRun(runId).then(run => {
        if (run.status === 'complete' || run.status === 'failed') {
          setStep('done')
          setLoadingResults(true)
          getResults(runId)
            .then(r => {
              setResults(r)
              setTimeout(() => resultsRef.current?.scrollIntoView({ behavior: 'smooth' }), 300)
            })
            .catch(console.error)
            .finally(() => setLoadingResults(false))
        }
      }).catch(console.error)
    }, 3000)
    return () => clearInterval(id)
  }, [step, runId])

  // Detect completion from SSE → fetch results
  useEffect(() => {
    const last = events[events.length - 1]
    if (last?.type === 'run_complete' || last?.type === 'error') {
      setStep('done')

      // Auto-fetch results
      if (runId) {
        setLoadingResults(true)
        getResults(runId)
          .then(r => {
            setResults(r)
            // Scroll to results after a short delay
            setTimeout(() => resultsRef.current?.scrollIntoView({ behavior: 'smooth' }), 300)
          })
          .catch(console.error)
          .finally(() => setLoadingResults(false))
      }
    }
  }, [events, runId])

  useEffect(() => {
    const agentEvt = [...events].reverse().find(e => e.type === 'agent_start')
    if (agentEvt?.data?.agent) setActiveAgent(agentEvt.data.agent)
  }, [events])

  const handleStart = async () => {
    setError(null)
    setResults(null)

    if (codeMode === 'file' && file && file.size > MAX_FILE_SIZE_BYTES) {
      setError(`File is too large (${formatBytes(file.size)}). Maximum allowed size is ${MAX_FILE_SIZE_MB} MB.`)
      return
    }

    try {
      let targetId: string
      if (codeMode === 'file' && file) {
        setIsUploading(true)
        setUploadProgress(0)
        try {
          const res = await uploadTargetFile(file, (pct) => setUploadProgress(pct))
          targetId = res.target_id
        } finally {
          setIsUploading(false)
        }
      } else {
        if (!targetName.trim() || !code.trim()) {
          setError('Name and code are required.')
          return
        }
        const res = await uploadTargetText(targetName, code)
        targetId = res.target_id
      }

      const run = await startRun(targetId, iterations)
      setRunId(run.run_id)
      setStep('running')
      clear()
    } catch (e: any) {
      setError(e.message)
    }
  }

  const handleReset = () => {
    setStep('upload')
    setRunId(null)
    setFile(null)
    setCode('')
    setTargetName('')
    setResults(null)
    clear()
  }

  const handleDownloadFix = async () => {
    if (!runId) return
    setDownloadingFix(true)
    setFixError(null)
    try {
      const { filename, fixed_code } = await getFix(runId)
      const blob = new Blob([fixed_code], { type: 'text/x-python' })
      const url  = URL.createObjectURL(blob)
      const a    = document.createElement('a')
      a.href     = url
      a.download = filename
      a.click()
      URL.revokeObjectURL(url)
    } catch (e: any) {
      setFixError('Could not generate fix. Try again.')
    } finally {
      setDownloadingFix(false)
    }
  }

  const handleDownload = async () => {
    if (!runId) return
    setDownloading(true)
    try {
      const report = await getReport(runId)
      const content = report.content ?? JSON.stringify(report, null, 2)
      const filename = report.target_name
        ? `${report.target_name}_report.md`
        : `run_${runId.slice(0, 8)}_report.md`
      const blob = new Blob([content], { type: 'text/markdown' })
      const url  = URL.createObjectURL(blob)
      const a    = document.createElement('a')
      a.href     = url
      a.download = filename
      a.click()
      URL.revokeObjectURL(url)
    } catch {
      // Report may not be ready yet — silently ignore
    } finally {
      setDownloading(false)
    }
  }

  // Derived result stats
  const bugs      = results?.execution_results?.filter(r => r.result_type === 'sat' || r.result_type === 'error') ?? []
  const verified  = results?.execution_results?.filter(r => r.result_type === 'unsat') ?? []
  const fixes     = results?.feedback?.priority_issues ?? []
  const totalExec = results?.execution_results?.length ?? 0

  return (
    <div className="flex h-full">
      {/* ── Left: Agent list ──────────────────────────────────── */}
      <aside className="w-60 shrink-0 border-r border-border-subtle flex flex-col">
        <div className="px-4 py-3 border-b border-border-subtle">
          <p className="section-label">AI Agents</p>
        </div>

        {backendDown && (
          <div className="mx-3 mt-3 rounded border border-status-analyzing/40 bg-status-analyzing/10 px-3 py-2">
            <p className="text-2xs font-bold text-status-analyzing uppercase tracking-widest">Backend Offline</p>
            <p className="text-2xs text-text-muted mt-1 leading-relaxed">
              Start FastAPI:<br />
              <span className="font-mono">uvicorn api.server:app<br />--reload --port 8000</span>
            </p>
          </div>
        )}

        <div className="flex-1 overflow-y-auto">
          {displayAgents.map(a => (
            <AgentListItem
              key={a.id}
              agent={a}
              active={activeAgent === a.agent_order}
              onClick={() => setActiveAgent(a.agent_order)}
            />
          ))}
        </div>
      </aside>

      {/* ── Center: Upload / Terminal / Results ───────────────── */}
      <div className="flex-1 flex flex-col p-6 gap-4 overflow-y-auto">

        {/* Upload card */}
        {step === 'upload' && (
          <div className="card space-y-5">
            <div className="flex items-center justify-between">
              <p className="section-label">Source Code Ingest</p>
              <div className="flex gap-2">
                {(['file', 'text'] as const).map(m => (
                  <button
                    key={m}
                    onClick={() => setCodeMode(m)}
                    className={clsx(
                      'px-3 py-1 text-2xs font-bold uppercase tracking-widest rounded-badge transition-colors',
                      codeMode === m
                        ? 'bg-accent-cyan text-bg-primary'
                        : 'text-text-muted border border-border-subtle hover:text-text-secondary'
                    )}
                  >
                    {m === 'file' ? 'Upload File' : 'Paste Code'}
                  </button>
                ))}
              </div>
            </div>

            {codeMode === 'file' ? (
              <>
              <label
                className={clsx(
                  'flex flex-col items-center justify-center h-40 rounded border-2 border-dashed',
                  'transition-colors cursor-pointer',
                  dragging
                    ? 'border-accent-cyan bg-accent-cyan/10 scale-[1.01]'
                    : file
                    ? 'border-accent-cyan bg-accent-cyan/5'
                    : 'border-border-subtle hover:border-accent-cyan'
                )}
                onDragOver={e => { e.preventDefault(); e.stopPropagation() }}
                onDragEnter={e => { e.preventDefault(); setDragging(true) }}
                onDragLeave={e => { e.preventDefault(); setDragging(false) }}
                onDrop={e => {
                  e.preventDefault()
                  setDragging(false)
                  const dropped = e.dataTransfer.files[0]
                  if (dropped && dropped.name.endsWith('.py')) {
                    setFile(dropped)
                    setError(null)
                  } else if (dropped) {
                    setError('Only .py files are accepted.')
                  }
                }}
              >
                <input
                  type="file"
                  accept=".py"
                  className="hidden"
                  onChange={e => setFile(e.target.files?.[0] ?? null)}
                />
                <Upload size={28} className={file || dragging ? 'text-accent-cyan' : 'text-text-muted'} />
                <p className="mt-2 text-sm text-text-secondary">
                  {dragging ? 'Drop to upload' : file ? file.name : 'Drop a .py file or click to browse'}
                </p>
                {file && (
                  <p className={clsx(
                    'text-xs mt-1',
                    file.size > MAX_FILE_SIZE_BYTES ? 'text-severity-critical' :
                    file.size > 5 * 1024 * 1024    ? 'text-status-analyzing' :
                                                     'text-text-muted',
                  )}>
                    {formatBytes(file.size)}
                    {file.size > MAX_FILE_SIZE_BYTES && ` — exceeds ${MAX_FILE_SIZE_MB} MB limit`}
                    {file.size > 5 * 1024 * 1024 && file.size <= MAX_FILE_SIZE_BYTES && ' — large file'}
                  </p>
                )}
              </label>

              {/* Upload progress bar */}
              {isUploading && (
                <div className="space-y-1 mt-1">
                  <div className="flex items-center justify-between text-xs text-text-muted">
                    <span>Uploading…</span>
                    <span>{uploadProgress}%</span>
                  </div>
                  <div className="h-1.5 w-full rounded-full bg-bg-elevated overflow-hidden">
                    <div
                      className="h-full bg-accent-cyan rounded-full transition-all duration-150"
                      style={{ width: `${uploadProgress}%` }}
                    />
                  </div>
                </div>
              )}
              </>
            ) : (
              <div className="space-y-3">
                <input
                  value={targetName}
                  onChange={e => setTargetName(e.target.value)}
                  placeholder="Target name (e.g. bank_account)"
                  className="w-full rounded border border-border-subtle bg-bg-elevated px-3 py-2 text-sm text-text-primary placeholder-text-muted focus:outline-none focus:border-accent-cyan"
                />
                <textarea
                  value={code}
                  onChange={e => setCode(e.target.value)}
                  placeholder="# Paste your Python code here..."
                  rows={10}
                  className="w-full rounded border border-border-subtle bg-bg-elevated px-3 py-2 font-mono text-sm text-text-primary placeholder-text-muted focus:outline-none focus:border-accent-cyan resize-none"
                />
              </div>
            )}

            {/* Iterations */}
            <div className="flex items-center gap-4">
              <p className="text-sm text-text-secondary shrink-0">Iterations:</p>
              {[
                { label: 'Quick (1)',     value: 1 },
                { label: 'Standard (3)', value: 3 },
                { label: 'Thorough (5)', value: 5 },
              ].map(opt => (
                <button
                  key={opt.value}
                  onClick={() => setIterations(opt.value)}
                  className={clsx(
                    'px-3 py-1.5 text-xs font-bold uppercase rounded-badge transition-colors',
                    iterations === opt.value
                      ? 'bg-accent-cyan text-bg-primary'
                      : 'border border-border-subtle text-text-muted hover:text-text-secondary'
                  )}
                >
                  {opt.label}
                </button>
              ))}
            </div>

            {error && <p className="text-severity-critical text-sm">{error}</p>}

            <button
              onClick={handleStart}
              disabled={
                backendDown ||
                isUploading ||
                (codeMode === 'file' ? !file || file.size > MAX_FILE_SIZE_BYTES : !code.trim())
              }
              className="btn-primary w-full h-12 disabled:opacity-40 disabled:cursor-not-allowed"
              title={backendDown ? 'Backend is offline — start the FastAPI server first' : undefined}
            >
              <Play size={16} />
              {backendDown ? 'BACKEND OFFLINE' : isUploading ? `UPLOADING… ${uploadProgress}%` : 'INITIATE ANALYSIS'}
            </button>

          </div>
        )}

        {/* Download report — always visible, enabled only when run is done */}
        <button
          onClick={handleDownload}
          disabled={step !== 'done' || downloading}
          className="w-full h-10 flex items-center justify-center gap-2 rounded border border-accent-cyan/40 text-accent-cyan text-xs font-bold uppercase tracking-widest transition-colors hover:bg-accent-cyan/10 disabled:opacity-30 disabled:cursor-not-allowed"
        >
          <Download size={14} />
          {downloading ? 'Downloading…' : 'Download Report'}
        </button>

        {/* Download fixed code */}
        <button
          onClick={handleDownloadFix}
          disabled={step !== 'done' || downloadingFix}
          className="w-full h-10 flex items-center justify-center gap-2 rounded border border-status-complete/40 text-status-complete text-xs font-bold uppercase tracking-widest transition-colors hover:bg-status-complete/10 disabled:opacity-30 disabled:cursor-not-allowed"
        >
          <Download size={14} />
          {downloadingFix ? 'Generating Fix…' : 'Download Latest System Fix'}
        </button>
        {fixError && <p className="text-severity-critical text-xs text-center">{fixError}</p>}

        {/* Terminal */}
        {(step === 'running' || step === 'done') && (
          <>
            <div className="flex items-center justify-between">
              <div>
                <p className="section-label">Pipeline Execution</p>
                {runId && (
                  <p className="mt-0.5 font-mono text-xs text-text-muted">Run ID: {runId}</p>
                )}
              </div>
              <button onClick={handleReset} className="btn-outline gap-1.5 text-xs">
                <RotateCcw size={13} /> New Run
              </button>
            </div>
            <TerminalPanel events={events} status={status} filename={file?.name ?? 'pipeline.log'} />
          </>
        )}

        {/* ── Results panel ─────────────────────────────────── */}
        {step === 'done' && (
          <div ref={resultsRef} className="space-y-5">

            {/* Loading state */}
            {loadingResults && (
              <div className="card flex items-center gap-3">
                <div className="h-4 w-4 rounded-full border-2 border-accent-cyan border-t-transparent animate-spin" />
                <p className="text-sm text-text-secondary">Loading results…</p>
              </div>
            )}

            {/* Summary bar */}
            {results && (
              <div className={clsx(
                'card border-l-4',
                bugs.length > 0 ? 'border-l-severity-critical' : 'border-l-status-complete'
              )}>
                <div className="flex items-center justify-between mb-3">
                  <p className="section-label">
                    {bugs.length > 0 ? '⚠ Verification Complete — Issues Found' : '✓ All Properties Verified'}
                  </p>
                  <span className="text-xs text-text-muted">{totalExec} verification{totalExec !== 1 ? 's' : ''} run</span>
                </div>
                <div className="flex gap-4">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 size={14} className="text-status-complete" />
                    <span className="text-sm text-status-complete font-bold">{verified.length} Verified</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <XCircle size={14} className="text-severity-critical" />
                    <span className="text-sm text-severity-critical font-bold">
                      {bugs.filter(b => b.result_type === 'sat').length} Violations
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <AlertTriangle size={14} className="text-status-analyzing" />
                    <span className="text-sm text-status-analyzing font-bold">
                      {bugs.filter(b => b.result_type === 'error').length} Errors
                    </span>
                  </div>
                </div>
              </div>
            )}

            {/* Bugs found */}
            {results && bugs.length > 0 && (
              <div className="space-y-3">
                <p className="section-label text-severity-critical">Bugs Found</p>
                {bugs.map(r => <BugCard key={r.id} result={r} />)}
              </div>
            )}

            {/* Verified */}
            {results && verified.length > 0 && (
              <div className="space-y-3">
                <p className="section-label text-status-complete">Verified Properties</p>
                {verified.map(r => <BugCard key={r.id} result={r} />)}
              </div>
            )}

            {/* Suggested fixes */}
            {results && fixes.length > 0 && (
              <div className="space-y-3">
                <p className="section-label text-accent-cyan">Suggested Fixes</p>
                {fixes.slice(0, 8).map((f, i) => <FixCard key={i} issue={f} />)}
              </div>
            )}

            {/* Improvement suggestions from LLM */}
            {results?.feedback?.improvement_suggestions?.length ? (
              <div className="card space-y-3">
                <p className="section-label">Improvement Suggestions</p>
                {results.feedback.improvement_suggestions.slice(0, 5).map((s, i) => (
                  <div key={i} className="border-b border-border-subtle/50 pb-3 last:border-0 last:pb-0 space-y-1">
                    <div className="flex items-center gap-2">
                      <span className={clsx(
                        'text-2xs font-bold uppercase tracking-widest px-2 py-0.5 rounded-badge',
                        s.severity === 'critical' ? 'bg-severity-critical/20 text-severity-critical' :
                        s.severity === 'high'     ? 'bg-status-analyzing/20 text-status-analyzing' :
                                                    'bg-border-subtle text-text-muted'
                      )}>
                        {s.severity}
                      </span>
                      <span className="text-xs text-text-muted">{s.category}</span>
                    </div>
                    <p className="text-sm text-text-primary">{s.issue}</p>
                    <p className="text-xs text-accent-cyan leading-relaxed">→ {s.suggestion}</p>
                  </div>
                ))}
              </div>
            ) : null}

            {/* Empty state — no bugs */}
            {results && totalExec > 0 && bugs.length === 0 && fixes.length === 0 && (
              <div className="card border-l-4 border-l-status-complete text-center py-6">
                <CheckCircle2 size={32} className="text-status-complete mx-auto mb-2" />
                <p className="text-status-complete font-bold">No bugs detected</p>
                <p className="text-text-muted text-sm mt-1">All properties verified successfully.</p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
