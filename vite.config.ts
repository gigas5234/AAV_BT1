import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { r4Api } from './server/r4/vite'

export default defineConfig({
  base: '/',
  // r4Api: /api/r4 for dev/preview (on Vercel, api/r4.ts serves it)
  plugins: [react(), tailwindcss(), r4Api()],
  build: {
    rollupOptions: {
      // event.html = the same app with its own <head> (Open Graph for /event); Vercel rewrites /event to it
      input: { main: 'index.html', event: 'event.html' },
    },
  },
})
