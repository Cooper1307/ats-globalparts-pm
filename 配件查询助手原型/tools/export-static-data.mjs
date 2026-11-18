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
const products = rows.map((row, i) => {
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
