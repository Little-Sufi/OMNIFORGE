/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: '#090a0d',
        surface: {
          50: '#181b22',
          100: '#13151b',
          200: '#0e1015',
          300: '#0a0b0f',
          border: '#1f2430',
          hover: '#1b1f2b'
        },
        forge: {
          cyan: '#00f0ff',
          emerald: '#00e599',
          amber: '#ffb300',
          crimson: '#ff3366',
          indigo: '#6366f1',
          violet: '#8b5cf6',
          muted: '#8b949e',
        }
      },
      fontFamily: {
        sans: ['Geist', 'Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'Consolas', 'monospace'],
      },
      boxShadow: {
        'glow-cyan': '0 0 15px -3px rgba(0, 240, 255, 0.25)',
        'glow-emerald': '0 0 15px -3px rgba(0, 229, 153, 0.25)',
        'glow-indigo': '0 0 15px -3px rgba(99, 102, 241, 0.25)',
        'panel': '0 4px 20px -2px rgba(0, 0, 0, 0.5)',
      },
      animation: {
        'pulse-subtle': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
      }
    },
  },
  plugins: [],
}
