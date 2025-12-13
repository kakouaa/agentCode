import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// Dev proxy so the browser talks only to Vite (no CORS pain).
// Backend should be running at the same port you used for Swagger, e.g. 5587.
const backend = process.env.VITE_BACKEND_URL ?? 'http://127.0.0.1:5587'

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': {
        target: backend,
        changeOrigin: true,
      },
    },
  },
})

