'use client'

import clsx from 'clsx'
import StatusBadge from './StatusBadge'
import type { Agent } from '@/lib/api'

interface Props {
  agent: Agent
  active?: boolean
  onClick?: () => void
}

export default function AgentListItem({ agent, active, onClick }: Props) {
  return (
    <button
      onClick={onClick}
      className={clsx(
        'w-full flex items-center justify-between px-4 py-3 text-left',
        'border-b border-border-subtle transition-colors',
        active
          ? 'border-l-[3px] border-l-accent-cyan bg-accent-cyan/5'
          : 'border-l-[3px] border-l-transparent hover:bg-white/[0.02]'
      )}
    >
      <div className="min-w-0 pr-2">
        <p className={clsx(
          'truncate text-base font-semibold',
          active ? 'text-accent-cyan' : 'text-text-primary'
        )}>
          {agent.name}
        </p>
        <p className="mt-0.5 truncate text-xs text-text-secondary">
          {agent.description}
        </p>
      </div>
      <StatusBadge status={agent.status as any} />
    </button>
  )
}
