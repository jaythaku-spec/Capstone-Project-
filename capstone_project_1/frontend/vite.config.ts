import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const backend = process.env.NETPULSE_API_URL ?? 'http://127.0.0.1:8001'
const proxy = { '^/api/': { target: backend, rewrite: (path: string) => path.slice(4) } }

export default defineConfig({
  plugins: [react()],
  server: { proxy },
  preview: { proxy },
})
