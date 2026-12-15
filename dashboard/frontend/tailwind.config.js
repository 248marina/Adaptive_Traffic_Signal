/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#05080e",
          900: "#080d16",
          850: "#0b1220",
          800: "#101a2b",
          750: "#16223a",
          700: "#1d2b45",
          600: "#2a3b5a",
        },
        signal: {
          400: "#34d399",
          500: "#10b981",
          600: "#059669",
        },
        caution: "#f59e0b",
        danger: "#f87171",
        info: "#60a5fa",
      },
      fontFamily: {
        sans: ['ui-sans-serif', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'Helvetica Neue', 'Arial', 'sans-serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'Consolas', 'Liberation Mono', 'monospace'],
      },
      boxShadow: {
        panel: "0 1px 0 0 rgba(255,255,255,0.04) inset, 0 18px 40px -28px rgba(0,0,0,0.9)",
      },
    },
  },
  plugins: [],
};
