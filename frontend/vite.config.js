import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  // permite importar os exemplos de ../contrato
  server: { host: true, fs: { allow: ['..'] } },
})
