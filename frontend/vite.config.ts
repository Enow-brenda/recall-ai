import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

// In development the app runs on Vite and the API on FastAPI; /api is proxied
// so the browser sees one origin, exactly like production.
const BACKEND_URL = process.env.RECALL_BACKEND_URL ?? 'http://localhost:8000'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: BACKEND_URL,
        changeOrigin: false,
      },
    },
  },
})
