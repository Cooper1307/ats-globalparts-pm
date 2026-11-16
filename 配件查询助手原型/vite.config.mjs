import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// 没有这个文件时，`vite build` 不会加载 React 插件，
// JSX 按经典模式编译成 React.createElement 但模块里没 import React，
// 产物打开就白屏（dev 模式因 server.mjs 手动传了插件而没事）。
export default defineConfig({
  plugins: [react()],
})
