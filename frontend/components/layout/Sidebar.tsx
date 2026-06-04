'use client'

import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import clsx from 'clsx'
import { LayoutDashboard, Cpu, Lightbulb, Settings, ShieldAlert, LogOut } from 'lucide-react'
import { createClient } from '@/lib/supabase'

const NAV = [
  { label: 'Dashboard', href: '/',        icon: LayoutDashboard },
  { label: 'Solver',    href: '/solver',  icon: Cpu },
  { label: 'Results',   href: '/results', icon: ShieldAlert },
  { label: 'Agent Flow',href: '/nodes',   icon: Lightbulb },
  { label: 'Settings',  href: '/settings',icon: Settings },
]

export default function Sidebar() {
  const path   = usePathname()
  const router = useRouter()

  const handleLogout = async () => {
    const supabase = createClient()
    await supabase.auth.signOut()
    router.push('/login')
    router.refresh()
  }

  return (
    <aside className="flex w-60 shrink-0 flex-col border-r border-border-subtle bg-bg-primary">
      {/* App name */}
      <div className="px-4 py-5 border-b border-border-subtle">
        <p className="font-mono text-base font-bold uppercase text-accent-cyan tracking-widest">
          BugSlayer AI
        </p>
        <p className="mt-0.5 font-mono text-2xs text-text-muted uppercase">
          Formal Verification System
        </p>
      </div>

      {/* Nav */}
      <nav className="flex-1 py-2">
        {NAV.map(item => {
          const active = item.href === '/' ? path === '/' : path.startsWith(item.href)
          const Icon = item.icon
          return (
            <Link
              key={item.label}
              href={item.href}
              className={clsx(
                'flex items-center gap-3 px-4 py-3 text-base transition-colors',
                active ? 'nav-active' : 'text-text-secondary hover:text-text-primary hover:bg-white/[0.02]'
              )}
            >
              <Icon size={20} aria-hidden />
              {item.label}
            </Link>
          )
        })}
      </nav>

      {/* Footer */}
      <div className="p-4 border-t border-border-subtle space-y-3">
        <p className="font-mono text-2xs text-text-muted uppercase tracking-widest">v1.0.0-ALPHA</p>
        <button
          onClick={handleLogout}
          className="flex w-full items-center gap-2 rounded px-2 py-1.5 text-xs text-text-muted hover:text-severity-critical hover:bg-severity-critical/10 transition-colors"
        >
          <LogOut size={14} />
          Sign out
        </button>
      </div>
    </aside>
  )
}
