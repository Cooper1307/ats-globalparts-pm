import express from 'express'
import { GoogleGenAI } from '@google/genai'
import { parse } from 'csv-parse/sync'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  OFFICIAL_CONTACT,
  formatPrice,
  detectQuestionLang,
  buildInquiryLinks,
  ensureClosingLine,
  rankCandidateProducts,
  buildCsvGroundedAnswer,
  normalizeSearchCode,
  matchesProductQuery,
  findCrossLinkedProducts,
  buildFindMoreFallback,
  buildProductJsonLd,
} from './src/config/siteConfig.js'
import {
  governProductCategory,
  inferGovernedVehicles,
  buildGovernanceSummary,
} from './src/config/categoryGovernance.js'
import {
  cleanProductTitle,
  buildCleaningSummary,
} from './src/config/productCleaner.js'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const CSV_PATH = process.env.PRODUCTS_CSV ||
  path.resolve(__dirname, '..', '全店商品_统一导入_464条_20261109.csv')

function splitList(value) {
  return String(value || '')
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

function normalizeProduct(row, index) {
  const regular = Number(row['Regular price'] || 0)
  const sale = Number(row['Sale price'] || 0)
  const title = String(row['Name'] || '')
  const sku = String(row['SKU'] || '').trim()
  const originalTitle = String(row['原始标题'] || '')
  const gov = governProductCategory(row)
  const vehicles = inferGovernedVehicles(title)
  const titleClean = cleanProductTitle(row, gov)

  return {
    id: index + 1,
    sku,
    name: title,
    cleanNameEn: titleClean.cleanNameEn,
    cleanNameZh: titleClean.cleanNameZh,
    titleCleanupFlags: titleClean.titleCleanupFlags,
    wasTitleCleaned: titleClean.wasTitleCleaned,
    hasUnverifiedCe: titleClean.hasUnverifiedCe,
    originalTitle,
    group: gov.group,
    groupEn: gov.groupEn,
    subCategory: gov.subCategory,
    categories: `${gov.group} > ${gov.subCategory}`,
    rawCategory: gov.rawCategory,
    rawGroup: gov.rawGroup,
    isGoverned: gov.isGoverned,
    governanceRule: gov.governanceRule,
    governanceReason: gov.governanceReason,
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
    vehicles,
    searchText: [
      sku, title, titleClean.cleanNameEn, titleClean.cleanNameZh, originalTitle,
      gov.group, gov.groupEn, gov.subCategory,
      row['Categories'], row['Tags'], row['Attribute 2 value(s)'],
      row['Short description'], row['Description'],
    ].join(' ').toLowerCase(),
    normalizedSearchText: normalizeSearchCode(`${sku} ${title} ${originalTitle}`),
  }
}

function stripInternalFields({ searchText, normalizedSearchText, ...publicProduct }) {
  return publicProduct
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
const governanceSummary = {
  ...buildGovernanceSummary(products),
  cleaning: buildCleaningSummary(products),
}
const categoryCount = new Map()
const categoryImage = new Map()
const subCategoryCount = new Map()
const vehicleCount = new Map()
const vehicleImage = new Map()
const capacityCount = new Map()
for (const product of products) {
  categoryCount.set(product.group, (categoryCount.get(product.group) || 0) + 1)
  if (!categoryImage.has(product.group) && product.images?.[0]) {
    categoryImage.set(product.group, product.images[0])
  }
  if (product.subCategory) {
    const key = `${product.group}::${product.subCategory}`
    subCategoryCount.set(key, (subCategoryCount.get(key) || 0) + 1)
  }
  for (const vehicle of product.vehicles) {
    vehicleCount.set(vehicle, (vehicleCount.get(vehicle) || 0) + 1)
    if (!vehicleImage.has(vehicle) && product.images?.[0]) {
      vehicleImage.set(vehicle, product.images[0])
    }
  }
  if (product.capacity) {
    capacityCount.set(product.capacity, (capacityCount.get(product.capacity) || 0) + 1)
  }
}

const app = express()
app.disable('x-powered-by')
app.use(express.json({ limit: '64kb' }))

app.get('/api/health', (_req, res) => {
  res.json({ ok: true, total: products.length })
})

app.get('/api/meta', (_req, res) => {
  res.json({
    total: products.length,
    categories: [...categoryCount.entries()]
      .map(([name, count]) => ({ name, count, sampleImage: categoryImage.get(name) || '' }))
      .sort((a, b) => b.count - a.count),
    subCategories: [...subCategoryCount.entries()]
      .map(([key, count]) => {
        const [group, name] = key.split('::')
        return { group, name, count }
      })
      .sort((a, b) => b.count - a.count),
    vehicles: [...vehicleCount.entries()]
      .map(([name, count]) => ({ name, count, sampleImage: vehicleImage.get(name) || '' }))
      .sort((a, b) => b.count - a.count),
    capacities: [...capacityCount.entries()]
      .map(([name, count]) => ({ name, count }))
      .sort((a, b) => b.count - a.count),
    governance: governanceSummary,
    source: {
      file: path.basename(CSV_PATH),
      nativeVehicleFieldFilled: products.filter((product) => product.vehicleModel).length,
      priced: products.filter((product) => product.price > 0).length,
      note: '已按《类目归类规则》五条准则完成全店 464 条商品分类与车型治理（不改 CSV 原文件，内存实时纠偏 151 条）。',
    },
  })
})

app.get('/api/governance/export.csv', (_req, res) => {
  const escapeCsv = (val) => `"${String(val ?? '').replace(/"/g, '""')}"`
  const header = [
    'SKU',
    '治理后英文分类',
    '治理后主分类',
    '治理后子分类',
    '清洗后规范英文标题',
    '清洗后中文品名',
    '标题清洗标记',
    '待核实CE标记',
    '原CSV分类',
    '参考匹配车型',
    '是否分类纠偏',
    '零售价',
    '原CSV英文标题',
  ].join(',')
  const lines = products.map((p) =>
    [
      p.sku,
      p.groupEn,
      p.group,
      p.subCategory,
      p.cleanNameEn,
      p.cleanNameZh,
      (p.titleCleanupFlags || []).join(' / '),
      p.hasUnverifiedCe ? '含待核实CE' : '',
      p.rawCategory,
      p.vehicles.join(' / '),
      p.isGoverned ? '已纠偏' : '原分类正确',
      p.price > 0 ? formatPrice(p.price, '') : '',
      p.name,
    ]
      .map(escapeCsv)
      .join(','),
  )
  const csvContent = '\uFEFF' + [header, ...lines].join('\r\n')
  res.setHeader('Content-Type', 'text/csv; charset=utf-8')
  res.setHeader('Content-Disposition', 'attachment; filename="ATS_464_Governed_Cleaned_Mapping.csv"')
  res.send(csvContent)
})

app.get('/api/governance/wp-sync-script.php', (req, res) => {
  const applyTitles = req.query.applyTitles === '1'
  const scriptLines = [
    '<?php',
    '/**',
    ' * ATS 独立站 (atsglobalparts.com) · 464 条商品分类与标题无损同步脚本',
    ' *（仅更新分类词条及可选清洗后英文标题，绝不重导商品、绝不碰图片与网址别名）',
    ' * 用法（先备份数据库，再在 D:\\ats-site\\public_html 目录下执行）：',
    ' *   wp eval-file ats_sync_governed_categories.php ATS_464_Governed_Cleaned_Mapping.csv',
    ' */',
    "if (!defined('ABSPATH')) { exit('请通过 wp eval-file 运行此脚本\\n'); }",
    "$csvFile = isset($args[0]) ? $args[0] : 'ATS_464_Governed_Cleaned_Mapping.csv';",
    `$applyCleanedTitles = ${applyTitles ? 'true' : 'false'}; // 若需同步更新清洗后的规范英文标题，保持为 true`,
    'if (!file_exists($csvFile)) { WP_CLI::error("找不到映射文件: {$csvFile}"); }',
    '$handle = fopen($csvFile, "r");',
    '$header = fgetcsv($handle);',
    '$updated = 0; $titleUpdated = 0; $skipped = 0;',
    'while (($row = fgetcsv($handle)) !== false) {',
    '  $sku = trim($row[0] ?? "");',
    '  $groupEn = trim($row[1] ?? "");',
    '  $cleanTitleEn = trim($row[4] ?? "");',
    '  if (!$sku || !$groupEn) { $skipped++; continue; }',
    '  $product_id = wc_get_product_id_by_sku($sku);',
    '  if (!$product_id) { $skipped++; continue; }',
    '  $term = term_exists($groupEn, "product_cat");',
    '  if (!$term) { $term = wp_insert_term($groupEn, "product_cat"); }',
    '  if (!is_wp_error($term)) {',
    '    $term_id = is_array($term) ? (int)$term["term_id"] : (int)$term;',
    '    wp_set_object_terms($product_id, [$term_id], "product_cat", false);',
    '    $updated++;',
    '  }',
    '  if ($applyCleanedTitles && $cleanTitleEn) {',
    '    wp_update_post(["ID" => $product_id, "post_title" => $cleanTitleEn]);',
    '    $titleUpdated++;',
    '  }',
    '}',
    'fclose($handle);',
    'WP_CLI::success("ATS 同步完成：已更新 {$updated} 条分类，更新 {$titleUpdated} 条规范标题，跳过 {$skipped} 条（零图片改动）。");',
  ]
  res.setHeader('Content-Type', 'text/plain; charset=utf-8')
  res.setHeader('Content-Disposition', 'attachment; filename="ats_sync_governed_categories.php"')
  res.send(scriptLines.join('\n'))
})

app.get('/api/products', (req, res) => {
  const {
    q = '', category = '', subCategory = '', vehicle = '', capacity = '',
    governedOnly = '', cleanedOnly = '', sort = 'relevance', page = '1', pageSize = '24', lang = 'zh',
  } = req.query
  const keyword = String(q).trim()
  let list = products

  if (keyword) {
    list = list.filter((product) => matchesProductQuery(product, keyword))
  }
  if (category) list = list.filter((product) => product.group === category)
  if (subCategory) list = list.filter((product) => product.subCategory === subCategory)
  if (vehicle) list = list.filter((product) => product.vehicles.includes(vehicle))
  if (governedOnly === '1' || governedOnly === 'true') {
    list = list.filter((product) => product.isGoverned)
  }
  if (cleanedOnly === '1' || cleanedOnly === 'true') {
    list = list.filter((product) => product.wasTitleCleaned)
  }
  if (capacity) {
    const wanted = String(capacity).toLowerCase().replace(/\s+/g, '')
    list = list.filter((product) => product.capacity.toLowerCase().replace(/\s+/g, '') === wanted)
  }

  if (sort === 'priceAsc') list = [...list].sort((a, b) => a.price - b.price)
  if (sort === 'priceDesc') list = [...list].sort((a, b) => b.price - a.price)
  if (sort === 'sku') list = [...list].sort((a, b) => a.sku.localeCompare(b.sku))
  // Latest Listed 带：CSV 行序倒序（id = 行序，行序即上架顺序）
  if (sort === 'latest') list = [...list].sort((a, b) => b.id - a.id)

  const size = Math.min(Math.max(Number(pageSize) || 24, 1), 100)
  const current = Math.max(Number(page) || 1, 1)
  const start = (current - 1) * size

  let findMore = null
  if (list.length === 0 && keyword) {
    const rawFallback = buildFindMoreFallback(products, {
      query: keyword,
      category: String(category || ''),
      vehicle: String(vehicle || ''),
      lang: lang === 'en' ? 'en' : detectQuestionLang(keyword),
      limit: 6,
    })
    findMore = {
      ...rawFallback,
      suggestions: rawFallback.suggestions.map(stripInternalFields),
    }
  }

  res.json({
    total: list.length,
    page: current,
    pageSize: size,
    items: list.slice(start, start + size).map(stripInternalFields),
    findMore,
  })
})

app.get('/api/products/:sku', (req, res) => {
  const rawSku = String(req.params.sku || '').trim()
  const normWanted = normalizeSearchCode(rawSku)
  const product =
    products.find((item) => item.sku === rawSku) ||
    products.find((item) => item.sku.toLowerCase() === rawSku.toLowerCase()) ||
    (normWanted.length >= 2
      ? products.find((item) => normalizeSearchCode(item.sku) === normWanted)
      : null)
  if (!product) return res.status(404).json({ error: '未找到该货号' })

  const detail = stripInternalFields(product)
  const crossLinked = findCrossLinkedProducts(products, product, 4)
  const jsonLd = buildProductJsonLd(product)

  res.json({
    ...detail,
    crossLinked: {
      ...crossLinked,
      items: crossLinked.items.map(stripInternalFields),
    },
    jsonLd,
  })
})

function formatCandidateContext(candidates) {
  return candidates.map((item, idx) => {
    const priceText = item.price > 0
      ? formatPrice(item.price)
      : '价格待确认 (Price to be confirmed)'
    return [
      `[候选 ${idx + 1}] 货号(SKU): ${item.sku}`,
      `- 英文标题(Name): ${item.name}`,
      item.originalTitle ? `- 原始标题: ${item.originalTitle}` : '',
      `- 分类(Categories): ${item.categories || item.group || '未分类'}`,
      `- 零售价(Regular price): ${priceText}`,
      `- 载重(Capacity): ${item.capacity || '未提供 (待人工确认)'}`,
      `- 材质(Material): ${item.material || '未提供 (待人工确认)'}`,
      `- CSV原生车型字段(Native Vehicle Model): ${item.vehicleModel || '未提供'}`,
      `- 标题识别车型(Title Reference Match): ${item.vehicles.length ? item.vehicles.join('、') : '未识别'}（注意：仅供参考匹配，非精确适配）`,
      item.shortDescription ? `- 简介: ${item.shortDescription.slice(0, 240)}` : '',
      item.description ? `- 详细描述摘录: ${item.description.slice(0, 320)}` : '',
    ].filter(Boolean).join('\n')
  }).join('\n\n')
}

app.post('/api/ask', async (req, res) => {
  const { question = '', sku = '', category = '', vehicle = '' } = req.body || {}
  const cleanQuestion = String(question || '').trim()
  const cleanSku = String(sku || '').trim()

  if (!cleanQuestion) {
    return res.status(400).json({ error: '请输入要咨询的配件问题' })
  }

  const apiKey = String(process.env.GEMINI_API_KEY || '').trim()
  if (!apiKey) {
    return res.status(503).json({
      error: '缺少 GEMINI_API_KEY，请在 Secrets 配置',
    })
  }

  const lang = detectQuestionLang(cleanQuestion)
  const candidates = rankCandidateProducts(products, {
    question: cleanQuestion,
    sku: cleanSku,
    category: String(category || '').trim(),
    vehicle: String(vehicle || '').trim(),
    limit: 8,
  })

  const candidateSkus = candidates.map((item) => item.sku)
  const inquiry = buildInquiryLinks({
    skus: cleanSku ? [cleanSku, ...candidateSkus] : candidateSkus,
    productName: candidates[0]?.name || '',
    question: cleanQuestion,
    lang,
  })

  const systemInstruction = [
    `你是 ${OFFICIAL_CONTACT.companyCn}（${OFFICIAL_CONTACT.companyEn}）的「配件查询助手」。`,
    '你必须严格遵守以下业务与合规红线：',
    '1. 只能基于下方提供的【CSV 候选商品真实数据】回答，严禁编造任何尺寸、材质、轴承型号、OEM号、价格、现货数量或交期。',
    '2. 数据中未提供或为空的字段，必须如实说明「待人工确认」（英文用 "to be confirmed by our team"）。',
    '3. 车型说明：CSV 原生车型字段 462/464 为空，目前的车型是从商品标题文字识别出来的，向客户介绍时必须明确表述为「参考匹配」（reference match based on title），绝不能冒充精确适配。',
    '4. 严禁使用任何绝对化承诺词汇：禁止出现 "100% compatible"、"guaranteed"、"zero risk"、"fully tested"。',
    '5. 金额格式：金额不写装饰性零尾（如 420 写成 $420，不写 $420.00；有实际小数如 $1.77、$98.58 照实写）。价格为 0 的商品如实写「价格待确认」。',
    '6. 语言跟随：客户用中文提问就用中文回答，客户用英文提问就用英文回答，其它语言同理。',
    `7. 每条回答结尾必须固定以「建议询价」（英文提问则以 "Inquiry Recommended (建议询价)"）收尾，附上具体推荐货号（SKU）以及唯一官方联系方式：官方邮箱 ${OFFICIAL_CONTACT.email}、官方 WhatsApp ${OFFICIAL_CONTACT.whatsappDisplay}（绝不出现任何个人手机号）。`,
  ].join('\n')

  const userPrompt = [
    `全店 CSV 概况：共 ${products.length} 条商品（有零售价 ${products.filter((p) => p.price > 0).length} 条，2 条价格待确认；原生车型字段仅 2 条有值）。`,
    cleanSku ? `客户当前指定咨询货号 (SKU)：${cleanSku}` : '客户正在进行自然语言找件/咨询。',
    `客户提问：${cleanQuestion}`,
    '',
    '【CSV 候选商品真实数据】',
    formatCandidateContext(candidates),
  ].join('\n')

  try {
    const ai = new GoogleGenAI({
      apiKey,
      httpOptions: {
        headers: {
          'User-Agent': 'aistudio-build',
        },
      },
    })

    const response = await ai.models.generateContent({
      model: 'gemini-4-hydrogen',
      contents: userPrompt,
      config: {
        systemInstruction,
      },
    })

    const rawText = response.text || (lang === 'zh' ? '暂未生成有效回复，请直接通过官方渠道询价。' : 'No response generated. Please contact our official team for inquiry.')
    const finalAnswer = ensureClosingLine(rawText, lang, inquiry.skus)

    return res.json({
      question: cleanQuestion,
      sku: cleanSku || null,
      lang,
      model: 'gemini-4-hydrogen',
      answer: finalAnswer,
      matchedProducts: candidates.map(({ searchText, ...item }) => item),
      inquiry,
      sourceFile: path.basename(CSV_PATH),
    })
  } catch (err) {
    console.warn('[/api/ask] Gemini call fallback to CSV grounded summary:', err?.message || err)
    const fallbackAnswer = buildCsvGroundedAnswer(candidates, {
      question: cleanQuestion,
      sku: cleanSku,
      lang,
      totalCount: products.length,
    })
    return res.json({
      question: cleanQuestion,
      sku: cleanSku || null,
      lang,
      model: 'gemini-4-hydrogen (csv-grounded)',
      answer: fallbackAnswer,
      matchedProducts: candidates.map(({ searchText, ...item }) => item),
      inquiry,
      sourceFile: path.basename(CSV_PATH),
    })
  }
})

if (process.argv.includes('--dev')) {
  const { createServer } = await import('vite')
  const vite = await createServer({
    root: __dirname,
    server: { middlewareMode: true, allowedHosts: true, hmr: false, ws: false },
    appType: 'spa',
  })
  app.get('/@vite/client', (_req, res) => {
    res.setHeader('Content-Type', 'application/javascript; charset=utf-8')
    res.send(`
const sheetsMap = new Map();
const linkSheetsMap = new Map();
if ("document" in globalThis) {
  document.querySelectorAll("style[data-vite-dev-id]").forEach((el) => {
    sheetsMap.set(el.getAttribute("data-vite-dev-id"), el);
  });
  document.querySelectorAll('link[rel="stylesheet"][data-vite-dev-id]').forEach((el) => {
    linkSheetsMap.set(el.getAttribute("data-vite-dev-id"), el);
  });
}
let lastInsertedStyle;
export function updateStyle(id, content) {
  if (linkSheetsMap.has(id)) return;
  let style = sheetsMap.get(id);
  if (!style) {
    style = document.createElement("style");
    style.setAttribute("type", "text/css");
    style.setAttribute("data-vite-dev-id", id);
    style.textContent = content;
    if (!lastInsertedStyle) {
      document.head.appendChild(style);
      setTimeout(() => { lastInsertedStyle = undefined; }, 0);
    } else {
      lastInsertedStyle.insertAdjacentElement("afterend", style);
    }
    lastInsertedStyle = style;
  } else {
    style.textContent = content;
  }
  sheetsMap.set(id, style);
}
export function removeStyle(id) {
  if (linkSheetsMap.has(id)) {
    document.querySelectorAll('link[rel="stylesheet"][data-vite-dev-id]').forEach((el) => {
      if (el.getAttribute("data-vite-dev-id") === id) el.remove();
    });
    linkSheetsMap.delete(id);
  }
  const style = sheetsMap.get(id);
  if (style) {
    document.head.removeChild(style);
    sheetsMap.delete(id);
  }
}
export function createHotContext() {
  return {
    data: {},
    accept() {},
    acceptExports() {},
    dispose() {},
    prune() {},
    invalidate() {},
    on() {},
    off() {},
    send() {},
  };
}
export function injectQuery(url, queryToInject) {
  if (url[0] !== "." && url[0] !== "/") return url;
  const pathname = url.replace(/[?#].*$/, "");
  const { search, hash } = new URL(url, "http://vite.dev");
  return \`\${pathname}?\${queryToInject}\${search ? "&" + search.slice(1) : ""}\${hash || ""}\`;
}
const BaseElement = globalThis.HTMLElement || class {};
export class ErrorOverlay extends BaseElement {
  close() {}
}
`)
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
