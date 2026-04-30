import type { Config } from 'tailwindcss'

const config: Config = {
  content: [
    './app/**/*.{ts,tsx}',
    './components/**/*.{ts,tsx}',
    './lib/**/*.{ts,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        bg: {
          primary:  '#0d0f13',
          surface:  '#13161d',
          elevated: '#1a1e28',
          status:   '#0a0c10',
        },
        border: {
          subtle: '#252a36',
          active: '#00d4d4',
        },
        accent: {
          cyan:    '#00d4d4',
          'cyan-dim': '#0a9e9e',
        },
        text: {
          primary:   '#e8ecf0',
          secondary: '#7a8494',
          muted:     '#4a5260',
        },
        status: {
          running:   '#00d4d4',
          analyzing: '#f59e0b',
          complete:  '#22c55e',
          halted:    '#ef4444',
          idle:      '#4a5260',
          syncing:   '#8b5cf6',
          offline:   '#6b7280',
        },
        severity: {
          critical: '#ef4444',
          warn:     '#f59e0b',
          info:     '#00d4d4',
        },
      },
      fontFamily: {
        sans: ['var(--font-inter)', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['var(--font-mono)', 'JetBrains Mono', 'Fira Code', 'monospace'],
      },
      fontSize: {
        '2xs': ['10px', { lineHeight: '14px', letterSpacing: '0.08em' }],
        xs:   ['11px', { lineHeight: '16px' }],
        sm:   ['12px', { lineHeight: '18px' }],
        base: ['13px', { lineHeight: '20px' }],
        md:   ['14px', { lineHeight: '20px' }],
        lg:   ['15px', { lineHeight: '22px' }],
        xl:   ['16px', { lineHeight: '24px' }],
        '2xl':['18px', { lineHeight: '26px' }],
        '3xl':['24px', { lineHeight: '32px' }],
        '4xl':['36px', { lineHeight: '44px' }],
      },
      spacing: {
        '1':  '4px',
        '2':  '8px',
        '3':  '12px',
        '4':  '16px',
        '5':  '20px',
        '6':  '24px',
        '8':  '32px',
        '10': '40px',
      },
      borderRadius: {
        badge:  '3px',
        btn:    '6px',
        card:   '8px',
        toggle: '12px',
      },
      boxShadow: {
        'cyan-glow': '0 0 0 1px #00d4d4',
        'red-glow':  '0 0 12px rgba(239,68,68,0.2)',
      },
      keyframes: {
        pulse_dot: {
          '0%, 100%': { transform: 'scale(1)', opacity: '1' },
          '50%':      { transform: 'scale(1.2)', opacity: '0.7' },
        },
        slide_in: {
          from: { opacity: '0', transform: 'translateY(4px)' },
          to:   { opacity: '1', transform: 'translateY(0)' },
        },
        conflict_pulse: {
          '0%, 100%': { opacity: '0.5' },
          '50%':      { opacity: '1' },
        },
      },
      animation: {
        'pulse-dot':      'pulse_dot 2s ease-in-out infinite',
        'slide-in':       'slide_in 150ms ease forwards',
        'conflict-pulse': 'conflict_pulse 1.5s ease-in-out infinite',
      },
    },
  },
  plugins: [],
}

export default config
