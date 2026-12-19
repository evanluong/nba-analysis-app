import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig, loadEnv } from 'vite'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  // Read the shared .env at the project root (one folder up).
  const env = loadEnv(mode, '..', '')
  const backendPort = env.BACKEND_PORT || '8000'
  const frontendPort = Number(env.FRONTEND_PORT || 5173)

  return {
    devtools: {
      // Remove this `apply` property to enable devtools for build as well
      apply: 'serve',
    },
    plugins: [react(), tailwindcss()],
    server: {
      port: frontendPort,
      // Forward /api/* to FastAPI so frontend code can use relative URLs
      // and the browser never hits CORS in development.
      proxy: {
        '/api': `http://127.0.0.1:${backendPort}`,
      },
    },
  }
})
