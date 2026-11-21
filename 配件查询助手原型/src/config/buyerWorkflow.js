/**
 * ATS 买家高级采购链路纯逻辑模块（前后端与单元测试共用）
 * - 批量粘贴货号查件（BOM 解析、归一化匹配、未命中寻源链接）
 * - 主力热推代表商品精选（覆盖 5 大类目，严格基于真实 CSV 记录）
 * - 最多 4 件规格参数并排对比矩阵生成与差异检测
 * - 最近浏览记录与常用采购清单本地管理
 */

import {
  OFFICIAL_CONTACT,
  formatPriceByLang,
  normalizeSearchCode,
  parseCleanSpecs,
  sanitizeComplianceText,
  translateCapacity,
  translateCategory,
  translateSubCategory,
  translateVehicle,
} from './siteConfig.js'
import { getDisplayProductName } from './quoteExport.js'

export const MAX_COMPARE_ITEMS = 4
export const MAX_RECENT_ITEMS = 8

const HEADER_LINE_RE = /^(?:sku|part\s*(?:no\.?|number|#)|item\s*code|货号|件号|型号)(?:[\s,;\t|]+(?:qty|quantity|count|数量|件数|备注|note|name|品名).*)$/i

/**
 * 解析多行批量货号粘贴输入：
 * 支持：
 * - 单行货号：TZ09-D075
 * - 货号 + 乘号 + 数量：TZ09-D075 x 4 / AC15*2 / kt 620 × 10
 * - Excel Tab / 逗号 / 分号两列：6-EVF-59TB\t6 或 AC15, 2
 * - 单行逗号分隔多个货号：AC15, kt620, TZ09-D075
 */
export function parseBatchSkuInput(rawText = '') {
  const text = String(rawText || '').trim()
  if (!text) return []

  const rawLines = text
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)

  const expandedLines = []
  for (const line of rawLines) {
    if (HEADER_LINE_RE.test(line)) continue

    // 检测是否为单行逗号/分号分隔的多货号列表（如 "AC15, kt620, TZ09-D075"），但不拆 "AC15, 4"
    const commaParts = line.split(/[;；,，]/).map((s) => s.trim()).filter(Boolean)
    if (commaParts.length >= 2) {
      const secondLooksLikeQty = /^\d{1,5}(?:\s*(?:pcs|pc|ea|sets?|units?|件|个|台|套))?$/i.test(commaParts[1])
      if (commaParts.length === 2 && secondLooksLikeQty) {
        expandedLines.push(line)
      } else {
        for (const part of commaParts) {
          expandedLines.push(part)
        }
      }
      continue
    }

    expandedLines.push(line)
  }

  const dedupMap = new Map()
  const ordered = []

  for (const line of expandedLines) {
    let rawCode = line
    let requestedQty = 1

    // 1. 匹配 Tab / 逗号 / 分号 / 竖线 分隔的「货号 + 数量」
    const delimMatch = line.match(/^(.+?)[\t,，;；|]+\s*(\d{1,5})(?:\s*(?:pcs|pc|ea|sets?|units?|件|个|台|套))?(?:[\t,，;；|].*)?$/i)
    if (delimMatch) {
      rawCode = delimMatch[1].trim()
      requestedQty = Math.max(1, Number(delimMatch[2]) || 1)
    } else {
      // 2. 匹配「货号 x 4 / 货号 × 4 / 货号 * 4」（避免误拆像 60*80 这样以纯数字开头的尺寸货号）
      const mulMatch = line.match(/^(.+?)\s+[x×*]\s*(\d{1,5})(?:\s*(?:pcs|pc|ea|sets?|units?|件|个|台|套))?$/i)
      const trailingQtyMatch = !mulMatch
        ? line.match(/^([A-Za-z0-9][A-Za-z0-9\-_*/. ]{1,36}?)\s+(\d{1,4})\s*(?:pcs|pc|ea|sets?|units?|件|个|台|套)$/i)
        : null
      const plainTrailingMatch = !mulMatch && !trailingQtyMatch
        ? line.match(/^([A-Za-z0-9][A-Za-z0-9\-_*/.]{2,32})\s{2,}(\d{1,4})$/)
        : null

      if (mulMatch) {
        rawCode = mulMatch[1].trim()
        requestedQty = Math.max(1, Number(mulMatch[2]) || 1)
      } else if (trailingQtyMatch) {
        rawCode = trailingQtyMatch[1].trim()
        requestedQty = Math.max(1, Number(trailingQtyMatch[2]) || 1)
      } else if (plainTrailingMatch) {
        rawCode = plainTrailingMatch[1].trim()
        requestedQty = Math.max(1, Number(plainTrailingMatch[2]) || 1)
      }
    }

    // 去除开头序号前缀如 "1. AC15" 或 "#1 AC15"
    rawCode = rawCode.replace(/^(?:#?\d+[.)、]\s+)/, '').trim()
    const normalizedCode = normalizeSearchCode(rawCode)
    if (!rawCode || normalizedCode.length < 2) continue

    const existing = dedupMap.get(normalizedCode)
    if (existing) {
      existing.requestedQty += requestedQty
      existing.occurrences += 1
    } else {
      const entry = {
        rawInput: line,
        rawCode,
        normalizedCode,
        requestedQty,
        occurrences: 1,
      }
      dedupMap.set(normalizedCode, entry)
      ordered.push(entry)
    }
  }

  return ordered
}

const CSV_SKU_HEADER_RE = /^(?:sku|part\s*(?:no\.?|number|code|#)|item\s*(?:no\.?|code)|model|货号|件号|配件编码|型号)$/i
const CSV_QTY_HEADER_RE = /^(?:qty|quantity|count|pcs|order\s*qty|数量|件数|采购数量)$/i
const CSV_NOTE_HEADER_RE = /^(?:note|notes|remark|remarks|comment|memo|spec|description|备注|说明|单品备注|车型备注)$/i

function splitDelimitedLine(line = '', delimiter = ',') {
  const cells = []
  let current = ''
  let inQuotes = false
  for (let i = 0; i < line.length; i++) {
    const ch = line[i]
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        current += '"'
        i++
      } else {
        inQuotes = !inQuotes
      }
    } else if (ch === delimiter && !inQuotes) {
      cells.push(current.trim())
      current = ''
    } else {
      current += ch
    }
  }
  cells.push(current.trim())
  return cells
}

function detectSpreadsheetDelimiter(lines = []) {
  const sample = lines.slice(0, 5)
  const scores = { '\t': 0, ',': 0, ';': 0 }
  for (const line of sample) {
    for (const delim of Object.keys(scores)) {
      const cols = splitDelimitedLine(line, delim)
      if (cols.length > 1) scores[delim] += cols.length - 1
    }
  }
  let best = ','
  let maxScore = 0
  for (const [delim, score] of Object.entries(scores)) {
    if (score > maxScore) {
      maxScore = score
      best = delim
    }
  }
  return best
}

/**
 * 解析采购上传的 CSV / TSV 表格（自动识别逗号/分号/制表符及 SKU、数量、备注列）
 */
export function parseSpreadsheetBomText(rawCsvText = '') {
  const clean = String(rawCsvText || '').replace(/^\uFEFF/, '').trim()
  if (!clean) {
    return {
      entries: [],
      delimiter: ',',
      detectedColumns: { skuCol: 0, qtyCol: 1, noteCol: -1, hasHeader: false },
      skippedRows: 0,
    }
  }

  const lines = clean
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)

  if (lines.length === 0) {
    return {
      entries: [],
      delimiter: ',',
      detectedColumns: { skuCol: 0, qtyCol: 1, noteCol: -1, hasHeader: false },
      skippedRows: 0,
    }
  }

  const delimiter = detectSpreadsheetDelimiter(lines)
  const firstRow = splitDelimitedLine(lines[0], delimiter)

  let skuCol = -1
  let qtyCol = -1
  let noteCol = -1
  let hasHeader = false

  firstRow.forEach((cell, idx) => {
    const header = String(cell || '').replace(/^\uFEFF/, '').trim()
    if (skuCol === -1 && CSV_SKU_HEADER_RE.test(header)) skuCol = idx
    else if (qtyCol === -1 && CSV_QTY_HEADER_RE.test(header)) qtyCol = idx
    else if (noteCol === -1 && CSV_NOTE_HEADER_RE.test(header)) noteCol = idx
  })

  if (skuCol !== -1 || qtyCol !== -1 || noteCol !== -1) {
    hasHeader = true
    if (skuCol === -1) skuCol = 0
  } else {
    skuCol = 0
    qtyCol = firstRow.length >= 2 ? 1 : -1
    noteCol = firstRow.length >= 3 ? 2 : -1
  }

  const startIdx = hasHeader ? 1 : 0
  const dedupMap = new Map()
  const ordered = []
  let skippedRows = 0

  for (let i = startIdx; i < lines.length; i++) {
    const cols = splitDelimitedLine(lines[i], delimiter)
    const rawCodeCell = String(cols[skuCol] || '')
      .replace(/^(?:#?\d+[.)、]\s+)/, '')
      .trim()
    const normalizedCode = normalizeSearchCode(rawCodeCell)
    if (!rawCodeCell || normalizedCode.length < 2) {
      skippedRows++
      continue
    }

    let requestedQty = 1
    if (qtyCol >= 0 && cols[qtyCol] !== undefined) {
      const qtyMatch = String(cols[qtyCol]).match(/\d+/)
      if (qtyMatch) requestedQty = Math.max(1, Number(qtyMatch[0]) || 1)
    }

    const lineNote = noteCol >= 0 && cols[noteCol] !== undefined
      ? sanitizeComplianceText(String(cols[noteCol]).trim()).slice(0, 120)
      : ''

    const existing = dedupMap.get(normalizedCode)
    if (existing) {
      existing.requestedQty += requestedQty
      existing.occurrences += 1
      if (lineNote && !existing.lineNote.includes(lineNote)) {
        existing.lineNote = existing.lineNote ? `${existing.lineNote}; ${lineNote}` : lineNote
      }
    } else {
      const entry = {
        rawInput: lines[i],
        rawCode: rawCodeCell,
        normalizedCode,
        requestedQty,
        lineNote,
        occurrences: 1,
      }
      dedupMap.set(normalizedCode, entry)
      ordered.push(entry)
    }
  }

  return {
    entries: ordered,
    delimiter,
    detectedColumns: { skuCol, qtyCol, noteCol, hasHeader },
    skippedRows,
  }
}

export const SAMPLE_BOM_CSV_TEMPLATE = '\uFEFF' + [
  'SKU,Qty,Line Note',
  'TZ09-D075,4,For EP ET153 fleet',
  'Z130D750-24A1,2,24V traction motor',
  'ZDS-24V-6N.M,2,Check brake torque',
  'AC15,1,Need CIF Rotterdam quote',
  'CUSTOM-OEM-9988,3,Confirm factory equivalent',
].join('\r\n')

/**
 * 导出批量查件匹配结果对照表（UTF-8 BOM CSV，包含已命中与未命中寻源清单）
 */
export function buildBatchMatchReportCsv({ matched = [], unmatched = [], lang = 'zh' } = {}) {
  const isEn = lang === 'en'
  const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`
  const header = (
    isEn
      ? ['Match Status', 'Input Code', 'Matched ATS SKU', 'Part Name', 'Qty', 'Ref Unit Price', 'Line Note']
      : ['匹配状态', '输入货号', '命中 ATS 货号', '商品名称', '采购数量', '参考单价', '单品备注']
  ).map(esc).join(',')

  const rows = []
  for (const row of Array.isArray(matched) ? matched : []) {
    const p = row.product || {}
    rows.push([
      isEn ? 'Matched' : '已命中',
      row.inputCode || '',
      p.sku || '',
      getDisplayProductName(p, lang),
      Math.max(1, Number(row.requestedQty) || 1),
      formatPriceByLang(p.price, lang),
      row.lineNote || '',
    ].map(esc).join(','))
  }
  for (const item of Array.isArray(unmatched) ? unmatched : []) {
    rows.push([
      isEn ? 'Unmatched (Manual Sourcing)' : '未命中（需人工寻源）',
      item.rawCode || '',
      '',
      isEn ? 'Forward to ATS team for cross-reference' : '请转发 ATS 团队人工核对替代件',
      Math.max(1, Number(item.requestedQty) || 1),
      '-',
      item.lineNote || '',
    ].map(esc).join(','))
  }

  return '\uFEFF' + [header, ...rows].join('\r\n')
}

/**
 * 将解析后的批量货号条目匹配到全店 464 条商品中，区分为「已命中」与「未命中」
 */
export function matchBatchSkuEntries(products = [], entries = []) {
  const list = Array.isArray(products) ? products : []
  const items = Array.isArray(entries) ? entries : []

  const exactLowerMap = new Map()
  const normSkuMap = new Map()
  for (const product of list) {
    const sku = String(product?.sku || '').trim()
    if (!sku) continue
    exactLowerMap.set(sku.toLowerCase(), product)
    const normSku = normalizeSearchCode(sku)
    if (normSku && !normSkuMap.has(normSku)) {
      normSkuMap.set(normSku, product)
    }
  }

  const matchedBySku = new Map()
  const matched = []
  const unmatched = []

  for (const entry of items) {
    const rawCode = String(entry?.rawCode || '').trim()
    const normCode = entry?.normalizedCode || normalizeSearchCode(rawCode)
    const qty = Math.max(1, Number(entry?.requestedQty) || 1)
    const lineNote = String(entry?.lineNote || '').trim()
    if (!rawCode || normCode.length < 2) continue

    let hit = exactLowerMap.get(rawCode.toLowerCase()) || null
    let matchType = 'exact_sku'

    if (!hit) {
      hit = normSkuMap.get(normCode) || null
      matchType = 'normalized_sku'
    }

    if (!hit && normCode.length >= 4) {
      hit = list.find((product) => {
        const pool = product?.normalizedSearchText || normalizeSearchCode(
          `${product?.sku || ''} ${product?.name || ''} ${product?.originalTitle || ''}`,
        )
        return pool.includes(normCode)
      }) || null
      matchType = 'title_code'
    }

    if (hit) {
      const existing = matchedBySku.get(hit.sku)
      if (existing) {
        existing.requestedQty += qty
        existing.inputCodes.push(rawCode)
        if (lineNote && !existing.lineNote.includes(lineNote)) {
          existing.lineNote = existing.lineNote ? `${existing.lineNote}; ${lineNote}` : lineNote
        }
      } else {
        const record = {
          inputCode: rawCode,
          inputCodes: [rawCode],
          requestedQty: qty,
          lineNote,
          matchType,
          product: hit,
        }
        matchedBySku.set(hit.sku, record)
        matched.push(record)
      }
    } else {
      unmatched.push({
        rawCode,
        normalizedCode: normCode,
        requestedQty: qty,
        lineNote,
      })
    }
  }

  return {
    totalInputCount: items.length,
    matchedCount: matched.length,
    unmatchedCount: unmatched.length,
    matched,
    unmatched,
  }
}

/**
 * 为批量查件中「未命中」的货号生成官方 WhatsApp / 邮件人工寻源链接
 */
export function buildUnmatchedSourcingLinks(unmatched = [], lang = 'zh') {
  const valid = (Array.isArray(unmatched) ? unmatched : []).filter((item) => item?.rawCode)
  const codeLines = valid.map((item, idx) =>
    lang === 'en'
      ? `${idx + 1}. Code: ${item.rawCode} | Qty: ${Math.max(1, Number(item.requestedQty) || 1)}`
      : `${idx + 1}. 待核货号：${item.rawCode} ｜ 数量：${Math.max(1, Number(item.requestedQty) || 1)}`,
  )

  const subject = lang === 'en'
    ? `[ATS Custom Sourcing] ${valid.length} Unlisted Part Number(s)`
    : `[ATS 人工寻源核价] ${valid.length} 款未收录货号请求核查`

  const bodyLines = lang === 'en'
    ? [
        `Unlisted SKUs from batch check (${valid.length} item(s)):`,
        '',
        ...codeLines,
        '',
        'Please confirm stock, equivalent options, and unit price.',
      ]
    : [
        `以下 ${valid.length} 款货号未在目录命中，请人工核查：`,
        '',
        ...codeLines,
        '',
        '请确认现货、替代型号与参考单价。',
      ]

  const summaryText = sanitizeComplianceText(bodyLines.join('\n'))
  return {
    email: OFFICIAL_CONTACT.email,
    whatsapp: OFFICIAL_CONTACT.whatsappDisplay,
    subject,
    summaryText,
    whatsappUrl: `https://wa.me/${OFFICIAL_CONTACT.whatsappNumber}?text=${encodeURIComponent(summaryText)}`,
    mailtoUrl: `mailto:${OFFICIAL_CONTACT.email}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(summaryText)}`,
  }
}

const FEATURED_CATEGORY_QUOTAS = [
  { group: '轮系', count: 2 },
  { group: '电气与电池', count: 2 },
  { group: '车身', count: 1 },
  { group: '手柄', count: 1 },
  { group: '整机设备', count: 2 },
]

/**
 * 从 464 条真实商品中挑选主力热推代表件（跨 5 大系统、必须有实拍图与真实价格）
 */
export function selectFeaturedCoreProducts(products = [], limit = 8) {
  const list = Array.isArray(products) ? products : []
  if (list.length === 0) return []

  const eligible = list.filter(
    (p) => p?.sku && Array.isArray(p.images) && p.images.length > 0 && Number(p.price) > 0,
  )
  const pool = eligible.length >= limit ? eligible : list

  const selected = []
  const usedSkus = new Set()

  const pickBestFromGroup = (groupName, wanted) => {
    const groupItems = pool
      .filter((p) => p.group === groupName && !usedSkus.has(p.sku))
      .sort((a, b) => {
        // 优先选择包含多图、清洗过标题且有车型标签的代表件
        const scoreA = (a.images?.length > 1 ? 3 : 0) + (a.vehicles?.length > 0 ? 2 : 0) + (a.capacity ? 1 : 0)
        const scoreB = (b.images?.length > 1 ? 3 : 0) + (b.vehicles?.length > 0 ? 2 : 0) + (b.capacity ? 1 : 0)
        return scoreB - scoreA || (a.id || 0) - (b.id || 0)
      })

    for (const item of groupItems) {
      if (wanted <= 0 || selected.length >= limit) break
      usedSkus.add(item.sku)
      selected.push(item)
      wanted -= 1
    }
  }

  for (const quota of FEATURED_CATEGORY_QUOTAS) {
    pickBestFromGroup(quota.group, quota.count)
  }

  for (const item of pool) {
    if (selected.length >= limit) break
    if (!usedSkus.has(item.sku)) {
      usedSkus.add(item.sku)
      selected.push(item)
    }
  }

  return selected.slice(0, limit)
}

/**
 * 切换对比列表中的货号（严格限制最多 4 件）
 */
export function toggleCompareSkuList(currentSkus = [], sku = '') {
  const cleanSku = String(sku || '').trim()
  const list = Array.isArray(currentSkus) ? currentSkus.filter(Boolean) : []
  if (!cleanSku) return { list, status: 'noop' }

  if (list.includes(cleanSku)) {
    return {
      list: list.filter((item) => item !== cleanSku),
      status: 'removed',
    }
  }

  if (list.length >= MAX_COMPARE_ITEMS) {
    return {
      list,
      status: 'limit',
    }
  }

  return {
    list: [...list, cleanSku],
    status: 'added',
  }
}

/**
 * 生成最多 4 件商品的规格参数并排对比行，并标记哪些行存在差异
 */
export function buildComparisonMatrix(products = [], lang = 'zh', titleLang = '') {
  const items = (Array.isArray(products) ? products : []).slice(0, MAX_COMPARE_ITEMS)
  if (items.length === 0) return { items: [], rows: [] }

  const isEn = lang === 'en'
  const tbd = isEn ? 'Confirm on quote' : '询价确认'
  const effectiveTitleLang = titleLang || lang

  const parsedMap = new Map()
  const extraSpecLabels = []
  const extraSpecSeen = new Set()

  for (const p of items) {
    const parsed = parseCleanSpecs(p.description || '', lang)
    const specDict = new Map()
    for (const row of parsed.specs) {
      if (!specDict.has(row.label)) {
        specDict.set(row.label, row.value)
      }
      if (!extraSpecSeen.has(row.label) && extraSpecLabels.length < 10) {
        extraSpecSeen.add(row.label)
        extraSpecLabels.push(row.label)
      }
    }
    parsedMap.set(p.sku, { parsed, specDict })
  }

  const baseRows = [
    {
      key: 'price',
      label: isEn ? 'Reference Price' : '参考单价',
      values: items.map((p) => formatPriceByLang(p.price, lang)),
    },
    {
      key: 'category',
      label: isEn ? 'Part System' : '配件大类',
      values: items.map((p) => translateCategory(p.group, lang) || tbd),
    },
    {
      key: 'subCategory',
      label: isEn ? 'Sub-Category' : '细分品类',
      values: items.map((p) => translateSubCategory(p.subCategory, lang) || tbd),
    },
    {
      key: 'capacity',
      label: isEn ? 'Load Capacity' : '额定载重',
      values: items.map((p) => (p.capacity ? translateCapacity(p.capacity, lang) : tbd)),
    },
    {
      key: 'material',
      label: isEn ? 'Material' : '材质',
      values: items.map((p) => {
        const mat = String(p.material || '').trim()
        return !mat || /^(none|n\/a|null|-|--|tbd|无|暂无)$/i.test(mat) ? tbd : mat
      }),
    },
    {
      key: 'vehicles',
      label: isEn ? 'Reference Vehicles' : '适用车型（参考）',
      values: items.map((p) =>
        p.vehicles?.length
          ? p.vehicles.map((v) => translateVehicle(v, lang)).join(isEn ? ', ' : '、')
          : tbd,
      ),
    },
    {
      key: 'availability',
      label: isEn ? 'Availability' : '供货状态',
      values: items.map((p) =>
        p.inStock
          ? (isEn ? 'In Stock' : '常备现货')
          : tbd,
      ),
    },
  ]

  const volumeValues = items.map((p) => parsedMap.get(p.sku)?.parsed?.volumePricing || '-')
  if (volumeValues.some((v) => v !== '-')) {
    baseRows.push({
      key: 'volumePricing',
      label: isEn ? 'Volume Pricing' : '阶梯参考价',
      values: volumeValues,
    })
  }

  const specRows = extraSpecLabels.map((specLabel) => ({
    key: `spec:${specLabel}`,
    label: specLabel,
    values: items.map((p) => parsedMap.get(p.sku)?.specDict.get(specLabel) || '-'),
  }))

  const rows = [...baseRows, ...specRows].map((row) => {
    const uniqueVals = new Set(row.values.map((v) => String(v || '').trim().toLowerCase()))
    return {
      ...row,
      hasDifference: items.length > 1 && uniqueVals.size > 1,
    }
  })

  return {
    items: items.map((p) => ({
      ...p,
      displayTitle: getDisplayProductName(p, effectiveTitleLang),
    })),
    rows,
  }
}

/**
 * 写入最近浏览记录（按 SKU 去重置顶，保留最多 8 条）
 */
export function pushRecentViewedItem(currentList = [], product = null, maxItems = MAX_RECENT_ITEMS) {
  if (!product?.sku) return Array.isArray(currentList) ? currentList : []
  const cleanSku = String(product.sku).trim()
  const filtered = (Array.isArray(currentList) ? currentList : []).filter(
    (entry) => entry && entry.sku !== cleanSku,
  )
  const snapshot = {
    sku: cleanSku,
    name: product.name || '',
    cleanNameZh: product.cleanNameZh || '',
    cleanNameEn: product.cleanNameEn || '',
    translations: product.translations || {},
    group: product.group || '',
    price: product.price ?? 0,
    image:
      product.featuredStudioImage ||
      (Array.isArray(product.images) ? product.images[0] || '' : product.image || ''),
    featuredStudioImage: product.featuredStudioImage || '',
    viewedAt: new Date().toISOString(),
  }
  return [snapshot, ...filtered].slice(0, maxItems)
}

/**
 * 保存常用采购清单（同名更新、新名追加，上限 12 份）
 */
export function saveNamedBuyingList(currentLists = [], { name = '', items = [] } = {}) {
  const cleanName = String(name || '').trim()
  const validItems = (Array.isArray(items) ? items : [])
    .filter((item) => item && item.sku)
    .map((item) => ({
      sku: String(item.sku).trim(),
      name: item.name || '',
      cleanNameZh: item.cleanNameZh || '',
      cleanNameEn: item.cleanNameEn || '',
      translations: item.translations || {},
      price: item.price ?? 0,
      customPrice: item.customPrice ?? '',
      lineNote: item.lineNote || '',
      qty: Math.max(1, Number(item.qty) || 1),
    }))

  if (!cleanName || validItems.length === 0) {
    return Array.isArray(currentLists) ? currentLists : []
  }

  const list = Array.isArray(currentLists) ? currentLists : []
  const now = new Date().toISOString()
  const existingIdx = list.findIndex(
    (entry) => String(entry?.name || '').trim().toLowerCase() === cleanName.toLowerCase(),
  )

  const record = {
    id: existingIdx >= 0 ? list[existingIdx].id : `list-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
    name: cleanName,
    updatedAt: now,
    totalSkus: validItems.length,
    totalQty: validItems.reduce((sum, item) => sum + item.qty, 0),
    items: validItems,
  }

  if (existingIdx >= 0) {
    const next = list.filter((_, idx) => idx !== existingIdx)
    return [record, ...next].slice(0, 12)
  }

  return [record, ...list].slice(0, 12)
}

/**
 * 将常用清单合并到当前询价单（同 SKU 累加数量）
 */
export function mergeBasketItems(currentBasket = [], incomingItems = []) {
  const result = (Array.isArray(currentBasket) ? currentBasket : []).map((item) => ({ ...item }))
  const indexBySku = new Map(result.map((item, idx) => [item.sku, idx]))

  for (const incoming of Array.isArray(incomingItems) ? incomingItems : []) {
    if (!incoming?.sku) continue
    const qty = Math.max(1, Number(incoming.qty) || 1)
    const idx = indexBySku.get(incoming.sku)
    if (idx !== undefined) {
      const prevNote = String(result[idx].lineNote || '').trim()
      const nextNote = String(incoming.lineNote || '').trim()
      result[idx] = {
        ...result[idx],
        name: incoming.name || result[idx].name || '',
        cleanNameZh: incoming.cleanNameZh || result[idx].cleanNameZh || '',
        cleanNameEn: incoming.cleanNameEn || result[idx].cleanNameEn || '',
        translations: {
          ...(result[idx].translations || {}),
          ...(incoming.translations || {}),
        },
        lineNote: nextNote && !prevNote.includes(nextNote)
          ? (prevNote ? `${prevNote}; ${nextNote}` : nextNote)
          : prevNote,
        qty: (Number(result[idx].qty) || 1) + qty,
      }
    } else {
      indexBySku.set(incoming.sku, result.length)
      result.push({
        sku: incoming.sku,
        name: incoming.name || '',
        cleanNameZh: incoming.cleanNameZh || '',
        cleanNameEn: incoming.cleanNameEn || '',
        translations: incoming.translations || {},
        price: incoming.price ?? null,
        customPrice: incoming.customPrice ?? '',
        lineNote: incoming.lineNote || '',
        qty,
      })
    }
  }

  return result
}

export const MAX_QUOTE_HISTORY = 30

export const QUOTE_HISTORY_STATUSES = [
  { key: 'draft', labelZh: '草稿', labelEn: 'Draft' },
  { key: 'sent', labelZh: '已发送', labelEn: 'Sent' },
  { key: 'followup', labelZh: '待跟进', labelEn: 'Follow-up' },
  { key: 'confirmed', labelZh: '已成交', labelEn: 'Confirmed' },
]

/**
 * 归档当前报价单快照至本地历史记录（最多保留 30 条，按最新更新时间倒序）
 */
export function upsertQuoteHistoryRecord(
  currentHistory = [],
  {
    id = '',
    quoteNo = '',
    status = 'draft',
    quoteLang = 'en',
    quoteMeta = {},
    buyerNote = '',
    items = [],
    estimatedSubtotalText = '',
    channel = '',
  } = {},
  maxRecords = MAX_QUOTE_HISTORY,
) {
  const validItems = (Array.isArray(items) ? items : [])
    .filter((item) => item && item.sku)
    .map((item) => ({
      sku: String(item.sku).trim(),
      name: item.name || '',
      cleanNameZh: item.cleanNameZh || '',
      cleanNameEn: item.cleanNameEn || '',
      translations: item.translations || {},
      price: item.price ?? 0,
      customPrice: item.customPrice ?? '',
      lineNote: item.lineNote || '',
      qty: Math.max(1, Number(item.qty) || 1),
    }))

  const list = Array.isArray(currentHistory) ? currentHistory : []
  if (validItems.length === 0) return list

  const now = new Date().toISOString()
  const safeStatus = QUOTE_HISTORY_STATUSES.some((s) => s.key === status) ? status : 'draft'
  const cleanMeta = {
    customerCompany: String(quoteMeta?.customerCompany || '').trim(),
    destination: String(quoteMeta?.destination || '').trim(),
    paymentTerm: String(quoteMeta?.paymentTerm || '').trim(),
    validityDays: String(quoteMeta?.validityDays || '').trim(),
    shipMode: String(quoteMeta?.shipMode || '').trim(),
  }

  const fingerprint = `${cleanMeta.customerCompany.toLowerCase()}|${quoteLang}|${validItems
    .map((i) => `${i.sku}:${i.qty}:${i.customPrice}`)
    .join(',')}`

  const existingIdx = id
    ? list.findIndex((r) => r?.id === id)
    : list.findIndex((r) => r?.fingerprint === fingerprint)

  const record = {
    id: existingIdx >= 0 ? list[existingIdx].id : `qh-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
    quoteNo: String(quoteNo || (existingIdx >= 0 ? list[existingIdx].quoteNo : '') || `ATS-Q-${now.slice(0, 10).replace(/-/g, '')}-${String(validItems.length).padStart(2, '0')}`),
    status: safeStatus,
    quoteLang: quoteLang || 'en',
    quoteMeta: cleanMeta,
    buyerNote: String(buyerNote || '').trim(),
    estimatedSubtotalText: String(estimatedSubtotalText || '').trim(),
    channel: String(channel || (existingIdx >= 0 ? list[existingIdx].channel : '') || '').trim(),
    totalSkus: validItems.length,
    totalQty: validItems.reduce((sum, i) => sum + i.qty, 0),
    skusPreview: validItems.slice(0, 4).map((i) => i.sku),
    items: validItems,
    fingerprint,
    createdAt: existingIdx >= 0 ? list[existingIdx].createdAt || now : now,
    updatedAt: now,
  }

  if (existingIdx >= 0) {
    const rest = list.filter((_, idx) => idx !== existingIdx)
    return [record, ...rest].slice(0, maxRecords)
  }
  return [record, ...list].slice(0, maxRecords)
}

export function updateQuoteHistoryStatus(currentHistory = [], id = '', nextStatus = 'sent') {
  if (!id || !QUOTE_HISTORY_STATUSES.some((s) => s.key === nextStatus)) {
    return Array.isArray(currentHistory) ? currentHistory : []
  }
  return (Array.isArray(currentHistory) ? currentHistory : []).map((entry) =>
    entry?.id === id ? { ...entry, status: nextStatus, updatedAt: new Date().toISOString() } : entry,
  )
}

export function removeQuoteHistoryRecord(currentHistory = [], id = '') {
  return (Array.isArray(currentHistory) ? currentHistory : []).filter((entry) => entry?.id !== id)
}
