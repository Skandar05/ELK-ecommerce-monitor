import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const apiTargetUrl = new URL(env.VITE_API_URL || 'http://127.0.0.1:5000')
  if (apiTargetUrl.hostname === 'localhost') {
    apiTargetUrl.hostname = '127.0.0.1'
  }

  return {
    plugins: [react()],
    server: {
      proxy: {
        '/api': {
          target: apiTargetUrl.origin,
          changeOrigin: true,
        },
      },
    },
  }
})
