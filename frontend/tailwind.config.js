/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        obsidian: '#07080f',
        navy: {
          950: '#0b0e1a',
          900: '#101526',
          800: '#161d35',
          700: '#1e2847',
        },
        forge: {
          400: '#a855f7',
          500: '#9333ea',
          600: '#7e22ce',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      boxShadow: {
        glow: '0 0 24px -4px rgba(168, 85, 247, 0.25)',
      },
    },
  },
  plugins: [],
};
