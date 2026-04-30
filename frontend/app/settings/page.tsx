'use client'

import { useEffect, useState } from 'react'
import {
  getConfig, patchConfig,
  getIntegrations, getCompliance, patchCompliance,
  type SystemConfig,
} from '@/lib/api'
import clsx from 'clsx'

function Toggle({ enabled, onChange }: { enabled: boolean; onChange: (v: boolean) => void }) {
  return (
    <button
      onClick={() => onChange(!enabled)}
      className={clsx(
        'relative h-6 w-11 rounded-toggle transition-colors duration-150',
        enabled ? 'bg-accent-cyan' : 'bg-border-subtle'
      )}
      role="switch"
      aria-checked={enabled}
    >
      <span className={clsx(
        'absolute top-1 h-4 w-4 rounded-full bg-white shadow transition-transform duration-150',
        enabled ? 'translate-x-5' : 'translate-x-1'
      )} />
    </button>
  )
}

const STATUS_COLORS: Record<string, string> = {
  active:  'text-status-running bg-status-running/15',
  offline: 'text-status-offline bg-status-offline/15',
  syncing: 'text-status-syncing bg-status-syncing/15',
}

export default function SettingsPage() {
  const [config,       setConfig]       = useState<SystemConfig | null>(null)
  const [integrations, setIntegrations] = useState<any[]>([])
  const [compliance,   setCompliance]   = useState<any[]>([])
  const [saving,       setSaving]       = useState(false)

  useEffect(() => {
    getConfig().then(setConfig).catch(console.error)
    getIntegrations().then(r => setIntegrations(r.integrations)).catch(console.error)
    getCompliance().then(r => setCompliance(r.standards)).catch(console.error)
  }, [])

  const updateEngine = async (key: keyof SystemConfig, value: boolean) => {
    if (!config) return
    const updated = { ...config, [key]: value }
    setConfig(updated)
    setSaving(true)
    await patchConfig({ [key]: value }).finally(() => setSaving(false))
  }

  const toggleCompliance = async (id: string, current: boolean) => {
    setCompliance(prev => prev.map(s => s.id === id ? { ...s, is_active: !current } : s))
    await patchCompliance(id, !current).catch(console.error)
  }

  return (
    <div className="p-8 max-w-5xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-4xl font-bold text-text-primary">Settings</h1>
          <p className="mt-1 text-md text-text-secondary">System configuration & integrations</p>
        </div>
        {saving && <span className="text-xs text-status-analyzing animate-pulse">Saving…</span>}
      </div>

      <div className="grid grid-cols-2 gap-6">
        {/* ── Left column ──────────────────────────────────── */}
        <div className="space-y-6">

          {/* Engine Preferences */}
          <div className="card">
            <p className="section-label mb-4">Engine Preferences</p>
            {config ? (
              <div className="space-y-4">
                {[
                  { label: 'Z3 Formal Verification', desc: 'SMT-based theorem proving', key: 'z3_engine_enabled' as keyof SystemConfig },
                  { label: 'LLM Heuristic Engine',   desc: 'Groq-powered spec extraction', key: 'llm_engine_enabled' as keyof SystemConfig },
                  { label: 'Static Analysis Tools',  desc: 'AST pattern matching', key: 'static_analysis_enabled' as keyof SystemConfig },
                ].map(({ label, desc, key }) => (
                  <div key={key} className="flex items-center justify-between py-1">
                    <div>
                      <p className="text-base text-text-primary font-medium">{label}</p>
                      <p className="text-xs text-text-muted">{desc}</p>
                    </div>
                    <Toggle
                      enabled={config[key] as boolean}
                      onChange={v => updateEngine(key, v)}
                    />
                  </div>
                ))}

                <div className="h-px bg-border-subtle" />
                <div>
                  <p className="text-xs text-text-muted uppercase tracking-widest mb-1">Active Model</p>
                  <p className="font-mono text-sm text-text-primary">{config.ai_model}</p>
                </div>
                <div>
                  <p className="text-xs text-text-muted uppercase tracking-widest mb-1">Context Window</p>
                  <p className="font-mono text-sm text-text-primary">{config.context_window_k}k tokens</p>
                </div>
              </div>
            ) : (
              <p className="text-text-muted text-sm">Loading…</p>
            )}
          </div>

          {/* API Integrations */}
          <div className="card">
            <p className="section-label mb-4">API Integrations</p>
            <div className="grid grid-cols-3 gap-3">
              {integrations.map(intg => (
                <div
                  key={intg.id}
                  className={clsx(
                    'rounded bg-bg-elevated border border-border-subtle p-3 flex flex-col gap-2 transition-shadow',
                    intg.status === 'active' && 'shadow-cyan-glow'
                  )}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-base font-bold text-text-primary truncate">{intg.service}</span>
                    <span className={clsx(
                      'text-2xs font-bold uppercase tracking-widest px-1.5 py-0.5 rounded-badge',
                      STATUS_COLORS[intg.status] ?? 'text-text-muted bg-text-muted/15'
                    )}>
                      {intg.status}
                    </span>
                  </div>
                  <p className="font-mono text-xs text-text-muted truncate">{intg.auth_detail}</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* ── Right column ─────────────────────────────────── */}
        <div className="space-y-6">

          {/* Compliance Standards */}
          <div className="card">
            <p className="section-label mb-4">Compliance Standards</p>
            <div className="space-y-3">
              {compliance.map(std => (
                <label key={std.id} className="flex items-center gap-3 cursor-pointer group">
                  <div
                    onClick={() => toggleCompliance(std.id, std.is_active)}
                    className={clsx(
                      'h-[18px] w-[18px] rounded shrink-0 flex items-center justify-center border transition-colors',
                      std.is_active
                        ? 'bg-accent-cyan border-accent-cyan'
                        : 'border-border-subtle bg-transparent group-hover:border-accent-cyan/50'
                    )}
                  >
                    {std.is_active && <span className="text-bg-primary text-xs font-bold">✓</span>}
                  </div>
                  <div>
                    <p className="text-base text-text-primary">{std.name}</p>
                    {std.is_active && std.active_label && (
                      <p className="text-2xs text-accent-cyan font-bold uppercase tracking-widest">
                        {std.active_label}
                      </p>
                    )}
                  </div>
                </label>
              ))}
            </div>

            {/* Notice box */}
            <div className="mt-4 rounded border-l-4 border-l-status-syncing bg-status-syncing/10 p-3">
              <p className="text-sm text-text-secondary leading-relaxed">
                Compliance checks are applied automatically during each verification run.
                Active standards are enforced as safety properties.
              </p>
            </div>
          </div>

        </div>
      </div>
    </div>
  )
}
