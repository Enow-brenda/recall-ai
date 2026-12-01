import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

// The web module is never served by Vite: it is built into app/web/dist and
// FastAPI serves it at /, next to the API under /api. During development,
// `npm run dev` rebuilds on every save; refresh http://localhost:8000.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: {
    outDir: 'dist',
    emptyOutDir: true,
  },
})
