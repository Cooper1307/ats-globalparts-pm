import { spawn } from 'node:child_process'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const port = 5178
const base = `http://localhost:${port}`
const child = spawn(process.execPath, ['server.mjs', '--dev'], {
  cwd: __dirname,
  env: { ...process.env, PORT: String(port) },
  stdio: ['ignore', 'pipe', 'pipe'],
})
let serverLog = ''
child.stdout.on('data', (chunk) => { serverLog += chunk.toString() })
child.stderr.on('data', (chunk) => { serverLog += chunk.toString() })

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

async function waitForServerReady(maxWaitMs = 8000) {
  const deadline = Date.now() + maxWaitMs
  while (Date.now() < deadline) {
    try {
      const res = await fetch(`${base}/api/health`)
      if (res.ok) return true
    } catch {
      // Server still booting
    }
    await wait(250)
  }
  return false
}

async function check(label, url, validator) {
  try {
    const response = await fetch(base + url)
    const text = await response.text()
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    const data = response.headers.get('content-type')?.includes('json') ? JSON.parse(text) : text
    const detail = validator(data)
    console.log(`PASS ${label} ${detail}`)
    return true
  } catch (error) {
    console.log(`FAIL ${label} :: ${error.message}`)
    return false
  }
}

let results = []
try {
  await waitForServerReady()
  results.push(await check('健康检查', '/api/health', (d) => `total=${d.total}`))
  results.push(await check('元信息', '/api/meta', (d) => `分类${d.categories.length} 车型词${d.vehicles.length} 载重${d.capacities.length}`))
  results.push(await check('关键词搜索', '/api/products?q=forklift&pageSize=2', (d) => `命中${d.total} 返回${d.items.length}`))
  results.push(await check('分类筛选', `/api/products?category=${encodeURIComponent('轮系')}&pageSize=2`, (d) => `命中${d.total}`))
  results.push(await check('车型词筛选', `/api/products?vehicle=${encodeURIComponent('叉车')}&pageSize=2`, (d) => `命中${d.total}`))
  results.push(await check('载重筛选', `/api/products?capacity=${encodeURIComponent('2 T')}&pageSize=2`, (d) => `命中${d.total}`))
  results.push(await check('价格排序', '/api/products?sort=priceAsc&pageSize=3', (d) => `前三=${d.items.map((i) => i.price).join(',')}`))
  results.push(await check('货号详情', '/api/products/AC15', (d) => `${d.sku} ${d.group} ${d.price}`))
  results.push(await check('前端页面', '/', (d) => `HTML ${d.length} 字符`))
  const meta = await fetch(base + '/api/meta').then((r) => r.json())
  if (meta.total !== 464) {
    console.log(`FAIL 数据条目数 :: 期望 464，实际 ${meta.total}`)
    results.push(false)
  } else {
    console.log('PASS 数据条目数 :: 464')
    results.push(true)
  }
} finally {
  child.kill('SIGTERM')
  await wait(300)
  if (child.exitCode === null) child.kill('SIGKILL')
}
if (results.some((item) => !item)) {
  console.log('---SERVER LOG---')
  console.log(serverLog.slice(-2000))
  process.exitCode = 1
} else {
  console.log('ALL PASS')
}
