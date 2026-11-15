// AI Studio Build 单进程入口。
// Build 模式只在仓库根目录跑 `npm run dev`，且只暴露 0.0.0.0:3000 一个端口。
// 本文件把启动锚定到「配件查询助手原型/server.mjs」——它已经是单进程：
// Express 同时提供 /api/* 并用 Vite 中间件托管前端，共用一个端口。
import { spawn } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.dirname(fileURLToPath(import.meta.url))
const protoDir = path.join(root, '配件查询助手原型')
const server = path.join(protoDir, 'server.mjs')
const building = process.argv.includes('--build')
const port = process.env.PORT || '3000'

// vite.js 可能在原型子目录 node_modules（本地），也可能在根目录 node_modules（Build 从根装依赖）
const viteCandidates = [
  path.join(protoDir, 'node_modules', 'vite', 'bin', 'vite.js'),
  path.join(root, 'node_modules', 'vite', 'bin', 'vite.js'),
]
const viteBin = viteCandidates.find((p) => fs.existsSync(p))

let child
if (building) {
  if (!viteBin) {
    console.error('找不到 vite，请先 npm install')
    process.exit(1)
  }
  child = spawn(process.execPath, [viteBin, 'build', '--emptyOutDir', 'false'], {
    cwd: protoDir,
    env: { ...process.env },
    stdio: 'inherit',
  })
} else {
  child = spawn(process.execPath, [server, '--dev'], {
    cwd: protoDir,
    env: { ...process.env, PORT: port, HOST: '0.0.0.0' },
    stdio: 'inherit',
  })
}

child.on('exit', (code) => process.exit(code ?? 0))
