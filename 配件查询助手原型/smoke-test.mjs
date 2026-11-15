import { spawn } from 'node:child_process'

const port = 5178
const base = `http://localhost:${port}`
// 冒烟测试刻意不带密钥跑：验证的是「缺 GEMINI_API_KEY 时给清晰报错」这条路径，
// 真实问答测试在有密钥的环境（AI Studio Build）里做。
const { GEMINI_API_KEY: _omit, ...childEnv } = process.env
const child = spawn(process.execPath, ['server.mjs', '--dev'], {
  cwd: process.cwd(),
  env: { ...childEnv, PORT: String(port) },
  stdio: ['ignore', 'pipe', 'pipe'],
})
let serverLog = ''
child.stdout.on('data', (chunk) => { serverLog += chunk.toString() })
child.stderr.on('data', (chunk) => { serverLog += chunk.toString() })

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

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
  await wait(4000)
  results.push(await check('健康检查', '/api/health', (d) => `total=${d.total}`))
  results.push(await check('元信息', '/api/meta', (d) => `分类${d.categories.length} 车型词${d.vehicles.length} 载重${d.capacities.length}`))
  results.push(await check('关键词搜索', '/api/products?q=forklift&pageSize=2', (d) => `命中${d.total} 返回${d.items.length}`))
  results.push(await check('分类筛选', `/api/products?category=${encodeURIComponent('轮系')}&pageSize=2`, (d) => `命中${d.total}`))
  results.push(await check('车型词筛选', `/api/products?vehicle=${encodeURIComponent('叉车')}&pageSize=2`, (d) => `命中${d.total}`))
  results.push(await check('载重筛选', `/api/products?capacity=${encodeURIComponent('2 T')}&pageSize=2`, (d) => `命中${d.total}`))
  results.push(await check('价格排序', '/api/products?sort=priceAsc&pageSize=3', (d) => `前三=${d.items.map((i) => i.price).join(',')}`))
  results.push(await check('货号详情', '/api/products/AC15', (d) => `${d.sku} ${d.group} ${d.price}`))
  results.push(await check('前端页面', '/', (d) => `HTML ${d.length} 字符`))
  // 问答接口：本测试环境刻意无密钥 → 应 503 并给出清晰报错；空问题 → 应 400
  try {
    const response = await fetch(base + '/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: 'filter for forklift', sku: 'AC15' }),
    })
    const data = await response.json()
    if (response.status === 503 && /GEMINI_API_KEY/.test(data.error)) {
      console.log(`PASS 问答缺密钥报错 ${data.error}`.trim())
      results.push(true)
    } else {
      console.log(`FAIL 问答缺密钥报错 :: HTTP ${response.status} ${JSON.stringify(data)}`)
      results.push(false)
    }
  } catch (error) {
    console.log(`FAIL 问答缺密钥报错 :: ${error.message}`)
    results.push(false)
  }
  try {
    const response = await fetch(base + '/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: '   ' }),
    })
    if (response.status === 400) {
      console.log('PASS 问答空问题拦截 400')
      results.push(true)
    } else {
      console.log(`FAIL 问答空问题拦截 :: HTTP ${response.status}`)
      results.push(false)
    }
  } catch (error) {
    console.log(`FAIL 问答空问题拦截 :: ${error.message}`)
    results.push(false)
  }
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
