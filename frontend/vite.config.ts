import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      // Browser calls /api/... on port 5173; Vite forwards it to the backend.
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
