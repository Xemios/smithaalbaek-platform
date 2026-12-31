/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        surface: '#f6f8fa',
        line: '#dde3ea',
        ink: '#0f172a',
        muted: '#475569',
        brand: { DEFAULT: '#0f3d5e', hover: '#0a2d46', soft: '#e8f1f8' },
        ok: { bg: '#ecfdf5', fg: '#065f46' },
        warn: { bg: '#fffbeb', fg: '#92400e' },
        err: { bg: '#fef2f2', fg: '#991b1b' },
      },
      fontFamily: {
        sans: ['system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'Helvetica Neue', 'Arial', 'sans-serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'Consolas', 'monospace'],
      },
    },
  },
  plugins: [],
};
