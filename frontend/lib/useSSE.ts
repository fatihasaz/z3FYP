'use client'

import { useEffect, useRef, useState } from 'react'

export interface SSEEvent {
  type: string
  run_id: string
  data?: any
}

export type SSEStatus = 'idle' | 'connecting' | 'open' | 'closed' | 'error'

export function useSSE(runId: string | null) {
  const [events, setEvents]   = useState<SSEEvent[]>([])
  const [status, setStatus]   = useState<SSEStatus>('idle')
  const sourceRef             = useRef<EventSource | null>(null)

  useEffect(() => {
    if (!runId) return

    // Close any existing connection
    sourceRef.current?.close()

    const BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
    const url  = `${BASE}/api/runs/${runId}/stream`

    setStatus('connecting')
    setEvents([])

    const es = new EventSource(url)
    sourceRef.current = es

    es.onopen = () => setStatus('open')

    es.onmessage = (e) => {
      try {
        const evt: SSEEvent = JSON.parse(e.data)
        setEvents(prev => [...prev, evt])

        if (evt.type === 'run_complete' || evt.type === 'error') {
          es.close()
          setStatus('closed')
        }
      } catch {
        // ignore parse errors
      }
    }

    es.onerror = () => {
      setStatus('error')
      es.close()
    }

    return () => {
      es.close()
      setStatus('closed')
    }
  }, [runId])

  const clear = () => setEvents([])

  return { events, status, clear }
}
