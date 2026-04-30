'use client'

import { useEffect, useState } from 'react'
import { health } from '@/lib/api'

export default function StatusBar() {
  const [connected, setConnected] = useState<boolean | null>(null)

  useEffect(() => {
    health()
      .then(() => setConnected(true))
      .catch(() => setConnected(false))
  }, [])

  return (
    <footer className="flex h-8 items-center border-t border-border-subtle bg-bg-status px-4 shrink-0">
      <div className="flex items-center gap-2 font-mono text-xs text-text-muted">
        <span className={
          connected === true  ? 'h-1.5 w-1.5 rounded-full bg-status-complete' :
          connected === false ? 'h-1.5 w-1.5 rounded-full bg-status-halted'  :
                                'h-1.5 w-1.5 rounded-full bg-status-idle'
        } />
        DB: {connected === true ? 'Connected' : connected === false ? 'Offline' : '…'}
      </div>
    </footer>
  )
}
