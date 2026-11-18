import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  // 嵌入主站子目录 /assistant/：资产相对路径引用（默认 '/' 会指向主站根导致 404）
  base: '/assistant/',
  server: {
    host: '0.0.0.0',
    port: 3000,
    allowedHosts: true,
    hmr: false,
    ws: false,
  },
})
