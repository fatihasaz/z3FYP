// REST calls go through the Next.js rewrite proxy (/api/* → backend).
// SSE (useSSE.ts) connects directly to the backend URL for reliable streaming.
const BASE = ''

async function getAuthHeader(): Promise<Record<string, string>> {
  const { createClient } = await import('./supabase')
  const supabase = createClient()
  const { data: { session }, error } = await supabase.auth.getSession()
  console.log('[api] getSession →', session ? `token[0:20]=${session.access_token.slice(0,20)}… exp=${session.expires_at}` : 'NO SESSION', error?.message ?? '')
  if (!session) return {}
  return { Authorization: `Bearer ${session.access_token}` }
}

// Sign out first so the middleware sees no session and won't bounce the redirect.
async function signOutAndRedirect(): Promise<never> {
  const { createClient } = await import('./supabase')
  await createClient().auth.signOut()
  window.location.href = '/login'
  throw new Error('Unauthorized')
}

async function req<T>(path: string, options?: RequestInit): Promise<T> {
  const auth = await getAuthHeader()
  const res = await fetch(`${BASE}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...auth, ...options?.headers },
  })

  if (res.status === 401) {
    // Access token may have expired — attempt a silent refresh before giving up.
    const { createClient } = await import('./supabase')
    const { data, error } = await createClient().auth.refreshSession()
    if (!error && data.session) {
      const freshHeaders = {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${data.session.access_token}`,
        ...options?.headers,
      }
      const retry = await fetch(`${BASE}${path}`, { ...options, headers: freshHeaders })
      if (retry.ok) return retry.json()
      if (retry.status !== 401) {
        const body = await retry.text()
        throw new Error(`${retry.status} ${retry.statusText}: ${body}`)
      }
    }
    return signOutAndRedirect()
  }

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

export const uploadTargetFile = async (
  file: File,
  onProgress?: (pct: number) => void,
): Promise<{ target_id: string; name: string; filename: string }> => {
  const auth = await getAuthHeader()
  const token = auth.Authorization?.replace('Bearer ', '') ?? null

  const doUpload = (accessToken: string | null) =>
    new Promise<{ target_id: string; name: string; filename: string }>((resolve, reject) => {
      const form = new FormData()
      form.append('file', file)

      const xhr = new XMLHttpRequest()
      xhr.open('POST', `${BASE}/api/targets/file`)
      if (accessToken) xhr.setRequestHeader('Authorization', `Bearer ${accessToken}`)

      if (onProgress) {
        xhr.upload.addEventListener('progress', (e) => {
          if (e.lengthComputable) onProgress(Math.round((e.loaded / e.total) * 100))
        })
      }

      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(JSON.parse(xhr.responseText))
        } else if (xhr.status === 401) {
          reject(Object.assign(new Error('Unauthorized'), { status: 401 }))
        } else {
          reject(new Error(`${xhr.status} ${xhr.statusText}: ${xhr.responseText}`))
        }
      }
      xhr.onerror = () => reject(new Error('Network error during upload'))
      xhr.send(form)
    })

  try {
    return await doUpload(token)
  } catch (err: any) {
    if (err?.status === 401) {
      const { createClient } = await import('./supabase')
      const { data, error } = await createClient().auth.refreshSession()
      if (!error && data.session) {
        return doUpload(data.session.access_token)
      }
      return signOutAndRedirect()
    }
    throw err
  }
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
