'use client'

import { useEffect, useRef } from 'react'
import clsx from 'clsx'
import type { SSEEvent } from '@/lib/useSSE'

function logColor(type: string) {
  switch (type) {
    case 'run_start':
    case 'agent_complete':
    case 'run_complete': return 'text-accent-cyan'
    case 'agent_start':  return 'text-accent-cyan'
    case 'iteration_start': return 'text-status-analyzing'
    case 'error':        return 'text-severity-critical'
    default:             return 'text-text-secondary'
  }
}

function formatEvent(evt: SSEEvent): string {
  const ts = new Date().toLocaleTimeString('en', { hour12: false })
  switch (evt.type) {
    case 'run_start':
      return `[${ts}] INIT  Pipeline started — target: ${evt.data?.target}, iterations: ${evt.data?.iterations}`
    case 'iteration_start':
      return `[${ts}] INFO  ── Iteration ${evt.data?.iteration}/${evt.data?.total} ──`
    case 'agent_start':
      return `[${ts}] INFO  Agent ${evt.data?.agent} [${evt.data?.name}] starting...`
    case 'agent_complete': {
      const summary = evt.data?.summary?.split('\n')[0] ?? ''
      return `[${ts}] INFO  Agent ${evt.data?.agent} [${evt.data?.name}] complete. ${summary}`
    }
    case 'run_complete':
      return `[${ts}] INFO  ✓ Run complete — verified: ${evt.data?.verified}, violations: ${evt.data?.violated}, errors: ${evt.data?.errors}`
    case 'error':
      return `[${ts}] ERROR ${evt.data?.message}`
    default:
      return `[${ts}] INFO  ${JSON.stringify(evt.data)}`
  }
}

interface Props {
  events: SSEEvent[]
  status: string
  filename?: string
}

export default function TerminalPanel({ events, status, filename = 'pipeline.log' }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [events])

  return (
    <div className="flex flex-col rounded bg-bg-status border border-border-subtle overflow-hidden">
      {/* Header bar */}
      <div className="flex items-center justify-between px-4 py-2 border-b border-border-subtle">
        <div className="flex items-center gap-1.5">
          <span className="h-3 w-3 rounded-full bg-severity-critical" />
          <span className="h-3 w-3 rounded-full bg-status-analyzing" />
          <span className="h-3 w-3 rounded-full bg-status-complete" />
          <span className="ml-3 font-mono text-xs uppercase text-text-muted tracking-widest">
            TERMINAL // {filename}
          </span>
        </div>
        <span className={clsx(
          'text-2xs font-bold uppercase tracking-widest px-2 py-0.5 rounded-badge',
          status === 'open'
            ? 'bg-status-running/15 text-status-running'
            : 'bg-text-muted/15 text-text-muted'
        )}>
          STREAMS: {status === 'open' ? 'ON' : 'OFF'}
        </span>
      </div>

      {/* Log lines */}
      <div className="flex-1 overflow-y-auto p-4 font-mono text-sm leading-[1.7] min-h-[260px] max-h-[400px]">
        {events.length === 0 ? (
          <p className="text-text-muted">
            {status === 'idle'
              ? '// Waiting for pipeline to start...'
              : '// Connecting to event stream...'}
          </p>
        ) : (
          events.map((evt, i) => (
            <div key={i} className={clsx('animate-slide-in', logColor(evt.type))}>
              {formatEvent(evt)}
            </div>
          ))
        )}
        <div ref={bottomRef} />
      </div>

      {/* Progress bar */}
      {status === 'open' && (
        <div className="h-1 bg-border-subtle">
          <div className="h-full bg-accent-cyan w-full origin-left animate-pulse opacity-60" />
        </div>
      )}
    </div>
  )
}
