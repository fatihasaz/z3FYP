// REST calls go through the Next.js rewrite proxy (/api/* → backend).
// SSE (useSSE.ts) connects directly to the backend URL for reliable streaming.
const BASE = ''

async function req<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  })
  if (!res.ok) {
    const body = await res.text()
    throw new Error(`${res.status} ${res.statusText}: ${body}`)
  }
  return res.json()
}

// ── Targets ────────────────────────────────────────────────────────────────────

export interface Target {
  id: string
  name: string
  filename: string
  created_at: string
}

export const listTargets = () => req<{ targets: Target[] }>('/api/targets/')

export const uploadTargetText = (name: string, source_code: string) =>
  req<{ target_id: string; name: string }>('/api/targets/text', {
    method: 'POST',
    body: JSON.stringify({ name, source_code }),
  })

export const uploadTargetFile = (file: File) => {
  const form = new FormData()
  form.append('file', file)
  return fetch(`${BASE}/api/targets/file`, { method: 'POST', body: form }).then(r => r.json())
}

// ── Runs ───────────────────────────────────────────────────────────────────────

export interface Run {
  id: string
  target_id: string
  iterations: number
  status: 'pending' | 'running' | 'complete' | 'failed'
  total_verifications: number
  verified_count: number
  violated_count: number
  error_count: number
  started_at: string
  completed_at: string | null
}

export const listRuns   = () => req<{ runs: Run[] }>('/api/runs/')
export const getRun     = (id: string) => req<Run>(`/api/runs/${id}`)
export const startRun   = (target_id: string, iterations = 3) =>
  req<{ run_id: string; status: string }>('/api/runs/', {
    method: 'POST',
    body: JSON.stringify({ target_id, iterations }),
  })

// ── Results ────────────────────────────────────────────────────────────────────

export const getResults = (run_id: string) => req<any>(`/api/runs/${run_id}/results`)
export const getReport  = (run_id: string) => req<any>(`/api/runs/${run_id}/report`)
export const getFix     = (run_id: string) => req<{ filename: string; fixed_code: string }>(`/api/runs/${run_id}/fix`)

// ── Agents ─────────────────────────────────────────────────────────────────────

export interface Agent {
  id: string
  name: string
  description: string
  agent_order: number
  status: 'running' | 'analyzing' | 'complete' | 'idle' | 'halted'
  updated_at: string
}

export const listAgents = () => req<{ agents: Agent[] }>('/api/agents/')

// ── Config ─────────────────────────────────────────────────────────────────────

export interface SystemConfig {
  id: string
  ai_model: string
  context_window_k: number
  z3_engine_enabled: boolean
  llm_engine_enabled: boolean
  static_analysis_enabled: boolean
}

export const getConfig         = () => req<SystemConfig>('/api/config/')
export const patchConfig       = (body: Partial<SystemConfig>) =>
  req('/api/config/', { method: 'PATCH', body: JSON.stringify(body) })

export const getIntegrations   = () => req<{ integrations: any[] }>('/api/config/integrations')
export const getCompliance     = () => req<{ standards: any[] }>('/api/config/compliance')
export const patchCompliance   = (id: string, is_active: boolean) =>
  req(`/api/config/compliance/${id}`, { method: 'PATCH', body: JSON.stringify({ is_active }) })

// ── Health ─────────────────────────────────────────────────────────────────────

export const health = () => req<{ status: string; supabase: string }>('/health')
