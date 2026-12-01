// 静态嵌入数据导出：直接复用原型治理引擎，避免与 Node API 口径分叉
// 用法：node tools/export-static-data.mjs
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { parse } from 'csv-parse/sync'
import { governProductCategory, inferGovernedVehicles } from '../src/config/categoryGovernance.js'
import { cleanProductTitle } from '../src/config/productCleaner.js'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const root = path.resolve(__dirname, '..')
const csvPath = path.resolve(root, '..', '全店商品_统一导入_464条_20261109.csv')
const outDir = path.resolve(root, 'dist', 'data')

const rows = parse(fs.readFileSync(csvPath), { columns: true, bom: true, skip_empty_lines: true, relax_column_count: true, relax_quotes: true })

// 剔除已下架（草稿）的商品：CSV 是 11-09 真源快照，之后下架 5 件，线上不再在售
// 来源：进度汇报/20261128_现行状态总表_增补.md（29686 电视 / 32308 RFID）、
//       进度汇报/20261130_重复件与输送辊下架_徽章460.md（30501 重复承载轮 / 29071、31173 输送辊）
const EXCLUDED_SKUS = new Set([
  '1601781321962', // 29686 Xiaomi TV（非叉车配件，11-28 下架）
  '1601962547070', // 32308 RFID 读写器（非叉车配件，11-28 下架）
  'ATS-PUW8075-6204-B', // 30501 重复承载轮（与 29046 正式件重复，11-30 下架；其数据按下方 FIXUP 归正）
  '1601722826496', // 29071 输送辊（非叉车配件，11-30 下架）
  '1601892146620', // 31173 输送辊（非叉车配件，11-30 下架）
])

// 补正：承载轮 29046（ATS-PUW8075-6204）是 11-09 CSV 导出后才建的，真源里只有它的重复孪生 -B；
// -B 已下架，把该行归正到正式号，图片换成站内主图（来源：本机库 ID 29046 实测）
const SKU_FIXUPS = {
  'ATS-PUW8075-6204-B': {
    SKU: 'ATS-PUW8075-6204',
    Images: 'https://atsglobalparts.com/wp-content/uploads/2026/11/ATS-PUW8075-6204_主图01_白底正面_v2_1000-3.png',
  },
}
for (const row of rows) {
  const fix = SKU_FIXUPS[String(row.SKU || '').trim()]
  if (fix) Object.assign(row, fix)
}
const keptRows = rows.filter((row) => !EXCLUDED_SKUS.has(String(row.SKU || '').trim()))

const products = keptRows.map((row, i) => {
  const gov = governProductCategory(row)
  const clean = cleanProductTitle(row, gov)
  return {
    id: i + 1,
    sku: String(row.SKU || '').trim(),
    name: String(row.Name || '').trim(),
    cleanNameEn: clean.cleanNameEn,
    cleanNameZh: clean.cleanNameZh,
    categories: gov.group,
    subCategory: gov.subCategory,
    vehicles: inferGovernedVehicles(String(row.Name || '')),
    capacity: String(row['Attribute 2 value(s)'] || '').trim(),
    price: Number(row['Regular price'] || 0) || 0,
    images: String(row.Images || '').split(/[;,]/).map((s) => s.trim()).filter(Boolean),
  }
})

const count = (fn) => {
  const m = new Map()
  for (const p of products) for (const key of fn(p)) if (key) m.set(key, (m.get(key) || 0) + 1)
  return [...m.entries()].map(([name, count]) => ({ name, count })).sort((a, b) => b.count - a.count)
}

const meta = {
  total: products.length,
  categories: count((p) => [p.categories]),
  subCategories: count((p) => [p.subCategory ? `${p.categories}::${p.subCategory}` : ''])
    .map((x) => { const [group, name] = String(x.name).split('::'); return { group, name, count: x.count } }),
  vehicles: count((p) => p.vehicles),
  capacities: count((p) => [p.capacity]),
}

fs.mkdirSync(outDir, { recursive: true })
fs.writeFileSync(path.join(outDir, 'products.json'), JSON.stringify(products))
fs.writeFileSync(path.join(outDir, 'meta.json'), JSON.stringify(meta))
console.log(`导出 ${products.length} 件，分类 ${meta.categories.length}，车型 ${meta.vehicles.length}，容量 ${meta.capacities.length}`)
