/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        background: '#F4F6F8',
        surface: '#FFFFFF',
        'surface-subtle': '#F8FAFC',
        'surface-raised': '#FFFFFF',
        'surface-border': '#E2E8F0',
        'surface-border-strong': '#CBD5E1',
        primary: {
          50: '#F8FAFC',
          100: '#F1F5F9',
          200: '#E2E8F0',
          300: '#94A3B8',
          400: '#64748B',
          500: '#334155',
          600: '#1E293B',
          700: '#0F172A',
          800: '#020617',
          900: '#020617',
        },
        institutional: {
          navy: '#0F172A',
          slate: '#1E293B',
          blue: '#1E3A8A',
          light: '#F8FAFC',
        },
        risk: {
          low: '#16A34A',      // Muted Emerald (Solvent)
          medium: '#D97706',   // Muted Amber (Distressed)
          high: '#DC2626',     // Muted Red / Rose (Defaulted)
          critical: '#991B1B',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      boxShadow: {
        'xs': '0 1px 2px 0 rgba(0, 0, 0, 0.05)',
        'sm': '0 1px 3px 0 rgba(0, 0, 0, 0.08), 0 1px 2px -1px rgba(0, 0, 0, 0.08)',
        'card': '0 1px 3px 0 rgba(0, 0, 0, 0.06), 0 1px 2px 0 rgba(0, 0, 0, 0.04)',
      }
    },
  },
  plugins: [],
}
