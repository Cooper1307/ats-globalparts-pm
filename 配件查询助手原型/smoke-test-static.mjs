// 纯静态模式冒烟测试：不起 Node 服务，直接读 dist/data/products.json + 原型纯函数
// 覆盖线上 /assistant/ 嵌入档（无 /api）的关键路径：数据新鲜度、详情本地拼装、findMore 兜底、整机⇄配件反链
// 用法：npm run build 且 node tools/export-static-data.mjs 之后执行 node smoke-test-static.mjs
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { findCrossLinkedProducts, buildProductJsonLd, buildFindMoreFallback } from './src/config/siteConfig.js'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const products = JSON.parse(fs.readFileSync(path.resolve(__dirname, 'dist/data/products.json'), 'utf-8'))
const meta = JSON.parse(fs.readFileSync(path.resolve(__dirname, 'dist/data/meta.json'), 'utf-8'))

const results = []
const check = (label, ok, detail = '') => {
  console[ok ? 'log' : 'error'](`${ok ? 'PASS' : 'FAIL'} ${label} ${detail}`)
  results.push(ok)
}

// 1) 数据新鲜度：460 条在售，下架 5 件不在，正式承载轮在
check('数据条目数', products.length === 460 && meta.total === 460, `products=${products.length} meta=${meta.total}`)
const gone = ['1601781321962', '1601962547070', 'ATS-PUW8075-6204-B', '1601722826496', '1601892146620']
const stillThere = gone.filter((sku) => products.some((p) => p.sku === sku))
check('下架件已剔除', stillThere.length === 0, stillThere.join(','))
check('正式承载轮在列', products.some((p) => p.sku === 'ATS-PUW8075-6204'))

// 2) 详情抽屉本地拼装（与 App.jsx DetailDrawer 静态分支同构）不抛错、形状够用
const mapped = products.map((p) => ({ ...p, group: p.categories }))
const target = mapped.find((p) => p.sku === 'AC15')
let detailOk = false
let detailInfo = ''
try {
  const cross = findCrossLinkedProducts(mapped, target, 4)
  const jsonLd = buildProductJsonLd(target)
  detailOk = Boolean(target) && Array.isArray(cross.items) && jsonLd && jsonLd['@type'] === 'Product' && jsonLd.sku === 'AC15'
  detailInfo = `cross=${cross.items.length} jsonld_sku=${jsonLd?.sku}`
} catch (err) {
  detailInfo = err.message
}
check('详情本地拼装', detailOk, detailInfo)

// 3) 整机→配件反链有推荐
const machine = mapped.find((p) => p.group === '整机设备')
const crossFromMachine = machine ? findCrossLinkedProducts(mapped, machine, 4) : { items: [] }
check('整机反链配件', crossFromMachine.items.length > 0, `${machine?.sku} → ${crossFromMachine.items.map((i) => i.sku).join(',')}`)

// 4) 静态 findMore：零命中词出兜底（suggestions 可为空数组但结构要在，customInquiry 有链接）
let fm = null
try {
  fm = buildFindMoreFallback(products, { query: 'ZZZ-NOT-EXIST-9999', lang: 'en', limit: 6 })
} catch (err) {
  check('静态 findMore 兜底', false, err.message)
}
if (fm) {
  const ok = Array.isArray(fm.suggestions) && Boolean(fm.customInquiry?.mailtoUrl)
  check('静态 findMore 兜底', ok, `suggestions=${fm.suggestions?.length} mailto=${Boolean(fm.customInquiry?.mailtoUrl)}`)
}

if (results.every(Boolean)) console.log('ALL STATIC PASS')
else process.exitCode = 1
