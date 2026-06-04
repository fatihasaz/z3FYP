'use client'

import { useState } from 'react'
import { createClient } from '@/lib/supabase'
import { ShieldCheck, Eye, EyeOff, Loader2, CheckCircle2 } from 'lucide-react'
import clsx from 'clsx'

type Mode = 'signin' | 'signup'

export default function LoginPage() {
  const [mode,     setMode]     = useState<Mode>('signin')
  const [email,    setEmail]    = useState('')
  const [password, setPassword] = useState('')
  const [confirm,  setConfirm]  = useState('')
  const [showPw,   setShowPw]   = useState(false)
  const [loading,  setLoading]  = useState(false)
  const [error,    setError]    = useState<string | null>(null)
  const [success,  setSuccess]  = useState<string | null>(null)

  const switchMode = (next: Mode) => {
    setMode(next)
    setError(null)
    setSuccess(null)
    setPassword('')
    setConfirm('')
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSuccess(null)

    if (mode === 'signup' && password !== confirm) {
      setError('Passwords do not match.')
      return
    }
    if (mode === 'signup' && password.length < 6) {
      setError('Password must be at least 6 characters.')
      return
    }

    setLoading(true)

    if (mode === 'signin') {
      // POST to a Route Handler so the session cookies are set via Set-Cookie headers
      // before navigation — the middleware can then read them reliably.
      const res = await fetch('/api/auth/signin', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      })
      if (!res.ok) {
        const data = await res.json()
        setError(data.error ?? 'Sign in failed.')
        setLoading(false)
        return
      }
      window.location.href = '/'
    } else {
      const supabase = createClient()
      const { error: authError } = await supabase.auth.signUp({ email, password })
      setLoading(false)
      if (authError) { setError(authError.message); return }
      setSuccess('Account created! Check your email to confirm, then sign in.')
      setMode('signin')
      setPassword('')
      setConfirm('')
    }
  }

  return (
    <div className="min-h-screen bg-bg-primary flex items-center justify-center p-4 relative overflow-hidden">

      {/* Background glow */}
      <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
        <div className="h-[600px] w-[600px] rounded-full bg-accent-cyan/5 blur-[120px]" />
      </div>

      {/* Dot grid */}
      <div
        className="pointer-events-none absolute inset-0 opacity-[0.03]"
        style={{
          backgroundImage: 'radial-gradient(circle, #00d4d4 1px, transparent 1px)',
          backgroundSize: '28px 28px',
        }}
      />

      {/* Card */}
      <div className="relative w-full max-w-sm">

        <div className="h-px w-full bg-gradient-to-r from-transparent via-accent-cyan to-transparent mb-8" />

        {/* Logo */}
        <div className="flex flex-col items-center gap-3 mb-8">
          <div className="flex h-12 w-12 items-center justify-center rounded-card border border-accent-cyan/30 bg-accent-cyan/10">
            <ShieldCheck size={24} className="text-accent-cyan" />
          </div>
          <div className="text-center">
            <p className="font-mono text-lg font-bold uppercase tracking-widest text-accent-cyan">
              BugSlayer AI
            </p>
            <p className="mt-0.5 font-mono text-2xs uppercase tracking-widest text-text-muted">
              Formal Verification System
            </p>
          </div>
        </div>

        {/* Tab switcher */}
        <div className="flex rounded-card border border-border-subtle bg-bg-elevated p-1 mb-4">
          {(['signin', 'signup'] as const).map(m => (
            <button
              key={m}
              type="button"
              onClick={() => switchMode(m)}
              className={clsx(
                'flex-1 rounded py-2 text-xs font-bold uppercase tracking-widest transition-all',
                mode === m
                  ? 'bg-accent-cyan text-bg-primary shadow'
                  : 'text-text-muted hover:text-text-secondary',
              )}
            >
              {m === 'signin' ? 'Sign In' : 'Create Account'}
            </button>
          ))}
        </div>

        {/* Form card */}
        <div className="rounded-card border border-border-subtle bg-bg-surface p-8 shadow-2xl">
          <h1 className="text-xl font-bold text-text-primary mb-1">
            {mode === 'signin' ? 'Welcome back' : 'Create your account'}
          </h1>
          <p className="text-sm text-text-muted mb-6">
            {mode === 'signin'
              ? 'Sign in to access the verification pipeline'
              : 'Start verifying code with Z3 + Groq'}
          </p>

          {/* Success banner */}
          {success && (
            <div className="flex items-start gap-2 rounded border border-status-complete/30 bg-status-complete/10 px-3 py-2.5 mb-4">
              <CheckCircle2 size={15} className="text-status-complete shrink-0 mt-0.5" />
              <p className="text-xs text-status-complete leading-relaxed">{success}</p>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">

            {/* Email */}
            <div className="space-y-1.5">
              <label className="text-xs font-semibold uppercase tracking-widest text-text-muted">
                Email
              </label>
              <input
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={e => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full rounded border border-border-subtle bg-bg-elevated px-4 py-2.5 text-sm text-text-primary placeholder-text-muted outline-none transition-colors focus:border-accent-cyan"
              />
            </div>

            {/* Password */}
            <div className="space-y-1.5">
              <label className="text-xs font-semibold uppercase tracking-widest text-text-muted">
                Password
              </label>
              <div className="relative">
                <input
                  type={showPw ? 'text' : 'password'}
                  autoComplete={mode === 'signin' ? 'current-password' : 'new-password'}
                  required
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full rounded border border-border-subtle bg-bg-elevated px-4 py-2.5 pr-10 text-sm text-text-primary placeholder-text-muted outline-none transition-colors focus:border-accent-cyan"
                />
                <button
                  type="button"
                  onClick={() => setShowPw(v => !v)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-text-muted hover:text-text-secondary transition-colors"
                >
                  {showPw ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
            </div>

            {/* Confirm password — sign-up only */}
            {mode === 'signup' && (
              <div className="space-y-1.5">
                <label className="text-xs font-semibold uppercase tracking-widest text-text-muted">
                  Confirm Password
                </label>
                <input
                  type={showPw ? 'text' : 'password'}
                  autoComplete="new-password"
                  required
                  value={confirm}
                  onChange={e => setConfirm(e.target.value)}
                  placeholder="••••••••"
                  className={clsx(
                    'w-full rounded border bg-bg-elevated px-4 py-2.5 text-sm text-text-primary placeholder-text-muted outline-none transition-colors',
                    confirm && confirm !== password
                      ? 'border-severity-critical focus:border-severity-critical'
                      : 'border-border-subtle focus:border-accent-cyan',
                  )}
                />
                {confirm && confirm !== password && (
                  <p className="text-2xs text-severity-critical">Passwords do not match</p>
                )}
              </div>
            )}

            {/* Error */}
            {error && (
              <p className="rounded border border-severity-critical/30 bg-severity-critical/10 px-3 py-2 text-xs text-severity-critical">
                {error}
              </p>
            )}

            {/* Submit */}
            <button
              type="submit"
              disabled={loading}
              className={clsx(
                'w-full mt-2 flex items-center justify-center gap-2 rounded-btn',
                'bg-accent-cyan py-3 text-sm font-bold uppercase tracking-widest text-bg-primary',
                'transition-all hover:bg-accent-cyan/90 active:scale-[0.98]',
                'disabled:opacity-50 disabled:cursor-not-allowed',
              )}
            >
              {loading ? (
                <>
                  <Loader2 size={15} className="animate-spin" />
                  {mode === 'signin' ? 'Signing in…' : 'Creating account…'}
                </>
              ) : (
                mode === 'signin' ? 'Sign In' : 'Create Account'
              )}
            </button>
          </form>
        </div>

        <div className="h-px w-full bg-gradient-to-r from-transparent via-accent-cyan/30 to-transparent mt-8" />

        <p className="mt-4 text-center font-mono text-2xs text-text-muted uppercase tracking-widest">
          v1.0.0-ALPHA · SECURE ACCESS
        </p>
      </div>
    </div>
  )
}
