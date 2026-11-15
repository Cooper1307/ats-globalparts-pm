import express from 'express'
import { parse } from 'csv-parse/sync'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const CSV_PATH = process.env.PRODUCTS_CSV ||
  path.resolve(__dirname, '..', '全店商品_统一导入_464条_20261109.csv')

// 车型词只从标题文字里识别，属于「从标题推断」，不是 CSV 原生字段。
// 原生 Vehicle Model 字段 462/464 为空，不能拿它做筛选。
const VEHICLE_WORDS = [
  ['叉车', /forklift|fork lift/i],
  ['电动托盘车', /pallet truck|pallet stacker|electric pallet/i],
  ['挖掘机', /excavator|diggers?/i],
  ['装载机', /wheel loader|loader/i],
  ['高空作业车', /aerial work|boom lift|scissor lift/i],
  ['牵引车', /tow tractor|tug/i],
  ['搬运车', /hand truck|trolley/i],
]
function splitList(value) {
  return String(value || '')
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

function normalizeProduct(row, index) {
  const categoryPath = String(row['Categories'] || '').trim()
  const [group, ...rest] = categoryPath.split('>').map((item) => item.trim()).filter(Boolean)
  const regular = Number(row['Regular price'] || 0)
  const sale = Number(row['Sale price'] || 0)
  const title = String(row['Name'] || '')
  return {
    id: index + 1,
    sku: String(row['SKU'] || '').trim(),
    name: title,
    originalTitle: String(row['原始标题'] || ''),
    group: group || '未分类',
    subCategory: rest.join(' > ') || '',
    categories: categoryPath,
    price: regular,
    salePrice: sale > 0 && sale < regular ? sale : null,
    images: splitList(row['Images']),
    inStock: String(row['In stock?'] || '') === '1',
    stock: String(row['Stock'] || ''),
    vehicleModel: String(row['Attribute 1 value(s)'] || '').trim(),
    capacity: String(row['Attribute 2 value(s)'] || '').trim(),
    material: String(row['Attribute 3 value(s)'] || '').trim(),
    shortDescription: String(row['Short description'] || '').trim(),
    description: String(row['Description'] || '').trim(),
    missing: String(row['缺失项'] || '').trim(),
    batch: String(row['所属批次'] || '').trim(),
    vehicles: VEHICLE_WORDS.filter(([, pattern]) => pattern.test(title)).map(([label]) => label),
    searchText: [
      row['SKU'], title, row['原始标题'], row['Categories'], row['Tags'],
      row['Attribute 2 value(s)'], row['Short description'], row['Description'],
    ].join(' ').toLowerCase(),
  }
}

function loadProducts() {
  if (!fs.existsSync(CSV_PATH)) {
    throw new Error(`找不到商品 CSV：${CSV_PATH}（可用环境变量 PRODUCTS_CSV 指定路径）`)
  }
  const raw = fs.readFileSync(CSV_PATH)
  const rows = parse(raw, {
    bom: true,
    columns: true,
    skip_empty_lines: true,
    relax_column_count: true,
    relax_quotes: true,
  })
  const products = rows.map(normalizeProduct)
  if (products.length !== 464) {
    console.warn(`[警告] CSV 解析出 ${products.length} 条，预期 464 条，请核对数据源`)
  }
  return products
}

const products = loadProducts()
const categoryCount = new Map()
const vehicleCount = new Map()
const capacityCount = new Map()
for (const product of products) {
  categoryCount.set(product.group, (categoryCount.get(product.group) || 0) + 1)
  for (const vehicle of product.vehicles) {
    vehicleCount.set(vehicle, (vehicleCount.get(vehicle) || 0) + 1)
  }
  if (product.capacity) {
    capacityCount.set(product.capacity, (capacityCount.get(product.capacity) || 0) + 1)
  }
}

const app = express()
app.disable('x-powered-by')

app.get('/api/health', (_req, res) => {
  res.json({ ok: true, total: products.length })
})

app.get('/api/meta', (_req, res) => {
  res.json({
    total: products.length,
    categories: [...categoryCount.entries()]
      .map(([name, count]) => ({ name, count }))
      .sort((a, b) => b.count - a.count),
    vehicles: [...vehicleCount.entries()]
      .map(([name, count]) => ({ name, count }))
      .sort((a, b) => b.count - a.count),
    capacities: [...capacityCount.entries()]
      .map(([name, count]) => ({ name, count }))
      .sort((a, b) => b.count - a.count),
    source: {
      file: path.basename(CSV_PATH),
      nativeVehicleFieldFilled: products.filter((product) => product.vehicleModel).length,
      priced: products.filter((product) => product.price > 0).length,
      note: '车型筛选项从商品标题文字识别，不是 CSV 原生字段；原生 Vehicle Model 字段大部分为空。',
    },
  })
})

app.get('/api/products', (req, res) => {
  const {
    q = '', category = '', vehicle = '', capacity = '',
    sort = 'relevance', page = '1', pageSize = '24',
  } = req.query
  const keyword = String(q).trim().toLowerCase()
  let list = products

  if (keyword) {
    list = list.filter((product) => product.searchText.includes(keyword))
  }
  if (category) list = list.filter((product) => product.group === category)
  if (vehicle) list = list.filter((product) => product.vehicles.includes(vehicle))
  if (capacity) {
    const wanted = String(capacity).toLowerCase().replace(/\s+/g, '')
    list = list.filter((product) => product.capacity.toLowerCase().replace(/\s+/g, '') === wanted)
  }

  if (sort === 'priceAsc') list = [...list].sort((a, b) => a.price - b.price)
  if (sort === 'priceDesc') list = [...list].sort((a, b) => b.price - a.price)
  if (sort === 'sku') list = [...list].sort((a, b) => a.sku.localeCompare(b.sku))

  const size = Math.min(Math.max(Number(pageSize) || 24, 1), 100)
  const current = Math.max(Number(page) || 1, 1)
  const start = (current - 1) * size

  res.json({
    total: list.length,
    page: current,
    pageSize: size,
    items: list.slice(start, start + size).map(({ searchText, ...product }) => product),
  })
})

app.get('/api/products/:sku', (req, res) => {
  const product = products.find((item) => item.sku === req.params.sku)
  if (!product) return res.status(404).json({ error: '未找到该货号' })
  const { searchText, ...detail } = product
  res.json(detail)
})

if (process.argv.includes('--dev')) {
  const { createServer } = await import('vite')
  const react = (await import('@vitejs/plugin-react')).default
  const vite = await createServer({
    root: __dirname,
    plugins: [react()],
    server: { middlewareMode: true },
    appType: 'spa',
  })
  app.use(vite.middlewares)
  const port = Number(process.env.PORT) || 3000
  app.listen(port, '0.0.0.0', () => {
    console.log(`配件查询助手原型（开发模式）：http://0.0.0.0:${port}`)
    console.log(`商品总数：${products.length}；数据源：${CSV_PATH}`)
  })
} else {
  const dist = path.resolve(__dirname, 'dist')
  app.use(express.static(dist))
  app.get(/^\/(?!api\/).*/, (_req, res) => res.sendFile(path.join(dist, 'index.html')))
  const port = Number(process.env.PORT) || 3000
  app.listen(port, '0.0.0.0', () => {
    console.log(`配件查询助手原型（运行模式）：http://0.0.0.0:${port}`)
    console.log(`商品总数：${products.length}；数据源：${CSV_PATH}`)
  })
}
