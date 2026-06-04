import clsx from 'clsx'

type Status = 'running' | 'analyzing' | 'complete' | 'halted' | 'idle' | 'syncing' | 'offline' | 'active' | 'pending' | 'failed'

const BADGE: Record<Status, { bg: string; text: string; label: string; dot?: boolean }> = {
  running:   { bg: 'bg-status-running/15',   text: 'text-status-running',   label: 'RUNNING',   dot: true },
  analyzing: { bg: 'bg-status-analyzing/15', text: 'text-status-analyzing', label: 'ANALYZING' },
  complete:  { bg: 'bg-status-complete/15',  text: 'text-status-complete',  label: 'COMPLETE' },
  halted:    { bg: 'bg-status-halted/15',    text: 'text-status-halted',    label: 'HALTED' },
  idle:      { bg: 'bg-text-muted/15',       text: 'text-text-muted',       label: 'IDLE' },
  syncing:   { bg: 'bg-status-syncing/15',   text: 'text-status-syncing',   label: 'SYNCING' },
  offline:   { bg: 'bg-status-offline/15',   text: 'text-status-offline',   label: 'OFFLINE' },
  active:    { bg: 'bg-status-running/15',   text: 'text-status-running',   label: 'ACTIVE' },
  pending:   { bg: 'bg-text-muted/15',       text: 'text-text-muted',       label: 'PENDING',   dot: true },
  failed:    { bg: 'bg-status-halted/15',    text: 'text-status-halted',    label: 'FAILED' },
}

export default function StatusBadge({ status }: { status: Status }) {
  const cfg = BADGE[status] ?? BADGE.idle
  return (
    <span
      className={clsx(
        'inline-flex items-center gap-1 rounded-badge px-2 py-0.5',
        'text-2xs font-bold uppercase tracking-widest',
        cfg.bg, cfg.text
      )}
      role="status"
      aria-live="polite"
    >
      {cfg.dot && (
        <span className={clsx('h-1.5 w-1.5 rounded-full bg-current animate-pulse-dot')} />
      )}
      {status === 'complete' && '✓ '}
      {cfg.label}
    </span>
  )
}
