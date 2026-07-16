import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // Lets `npm run dev` talk to a backend running standalone on :8000
      // using the same relative "/api" calls the production single-service
      // build uses — no VITE_API_BASE_URL needed for the common case.
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
