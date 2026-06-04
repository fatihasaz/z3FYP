import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'BugSlayer AI',
  description: 'Multi-Agent Formal Verification powered by Z3 + Groq',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
