/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        stadium: {
          bg: "#0b1220",
          panel: "#121a2b",
          border: "#1f2a44",
          accent: "#22d3ee",
          low: "#22c55e",
          medium: "#eab308",
          high: "#ef4444",
        },
      },
    },
  },
  plugins: [],
}
