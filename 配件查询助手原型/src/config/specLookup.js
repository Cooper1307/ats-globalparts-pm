/**
 * ATS 精准规格直筛、旧件识图匹配与可分享报价链接纯逻辑模块
 * （供前端、Express 后端与单元测试共用）
 */

import {
  OFFICIAL_CONTACT,
  normalizeSearchCode,
  rankCandidateProducts,
  sanitizeComplianceText,
  translateCategory,
} from './siteConfig.js'
import { matchBatchSkuEntries } from './buyerWorkflow.js'

export const STANDARD_VOLTAGES = ['12V', '24V', '36V', '48V', '72V', '80V']

export const COMMON_WHEEL_DIMENSIONS = [
  '100×51',
  '125×50',
  '150×70',
  '170×60',
  '260×85',
  '60×160',
]

/**
 * 从单条商品的标题与描述中提取规范化电压列表与毫米尺寸列表（纯正则提取，不编造）
 */
export function extractProductSpecs(product = {}) {
  const pool = [
    product?.name || '',
    product?.cleanNameEn || '',
    product?.shortDescription || '',
    product?.description || '',
  ].join(' ')

  const voltageSet = new Set()
  for (const m of pool.matchAll(/\b(12|24|36|48|72|80)\s*V\b/gi)) {
    voltageSet.add(`${m[1]}V`)
  }

  const dimSet = new Set()
  for (const m of pool.matchAll(/\b(\d{2,3})\s*[x×\*]\s*(\d{2,3})(?:\s*[x×\*]\s*(\d{2,3}))?\b/gi)) {
    const a = Number(m[1])
    const b = Number(m[2])
    if (a < 15 || b < 15 || a > 2000 || b > 2000) continue
    dimSet.add(`${a}x${b}`)
    if (m[3]) {
      const c = Number(m[3])
      if (c >= 10 && c <= 2000) {
        dimSet.add(`${a}x${b}x${c}`)
      }
    }
  }

  return {
    voltages: [...voltageSet],
    dimensions: [...dimSet],
  }
}

/**
 * 将用户输入的尺寸（如 "100×51 mm"、"100*51"、"100 51"、"100-51"）解析为标准对比结构
 */
export function normalizeDimensionQuery(raw = '') {
  const clean = String(raw || '')
    .trim()
    .replace(/mm|毫米/gi, '')
    .trim()
  if (!clean) return null

  const nums = clean.match(/\d{2,4}/g)
  if (!nums || nums.length === 0) return null

  const parsed = nums.map((n) => Number(n)).filter((n) => Number.isFinite(n) && n >= 10 && n <= 3000)
  if (parsed.length === 0) return null

  if (parsed.length >= 2) {
    const [a, b, c] = parsed
    const primary = `${a}x${b}`
    const reversed = `${b}x${a}`
    const triple = c ? `${a}x${b}x${c}` : ''
    return {
      raw: clean,
      display: c ? `${a}×${b}×${c}` : `${a}×${b}`,
      primary,
      reversed,
      triple,
      numbers: parsed.slice(0, 3),
    }
  }

  return {
    raw: clean,
    display: String(parsed[0]),
    primary: String(parsed[0]),
    reversed: String(parsed[0]),
    triple: '',
    numbers: [parsed[0]],
  }
}

/**
 * 判断商品是否符合用户筛选的电压（12V / 24V / 36V / 48V）
 */
export function matchesVoltageFilter(product, rawVoltage = '') {
  const target = String(rawVoltage || '').trim().toUpperCase().replace(/\s+/g, '')
  if (!target) return true
  const normalizedTarget = target.endsWith('V') ? target : `${target}V`
  const list = Array.isArray(product?.voltages)
    ? product.voltages
    : extractProductSpecs(product).voltages
  return list.includes(normalizedTarget)
}

/**
 * 判断商品是否符合用户筛选的尺寸（支持 100×51 与 51×100 互换容错）
 */
export function matchesDimensionFilter(product, rawDim = '') {
  const query = normalizeDimensionQuery(rawDim)
  if (!query) return true

  const dims = Array.isArray(product?.dimensions)
    ? product.dimensions
    : extractProductSpecs(product).dimensions

  if (query.numbers.length >= 2) {
    if (query.triple && dims.includes(query.triple)) return true
    if (dims.includes(query.primary) || dims.includes(query.reversed)) return true

    // 兜底：部分商品标题使用如 100x51x20 时，前两维同样命中
    const prefixA = `${query.primary}x`
    const prefixB = `${query.reversed}x`
    if (dims.some((d) => d.startsWith(prefixA) || d.startsWith(prefixB))) {
      return true
    }
    return false
  }

  // 单个毫米数字（如仅量出外径 150）
  const single = String(query.numbers[0])
  return dims.some((d) => d.split('x').includes(single))
}

/**
 * 结合卡尺尺寸、电压、配件大类、识图提取代码与关键词，在真实 464 件目录中综合打分匹配
 */
export function matchProductsBySpecs(
  products = [],
  {
    dimension = '',
    voltage = '',
    category = '',
    keywords = [],
    detectedCodes = [],
    notes = '',
    limit = 8,
    lang = 'zh',
  } = {},
) {
  const isEn = lang === 'en'
  const list = Array.isArray(products) ? products : []
  const maxItems = Math.min(Math.max(Number(limit) || 8, 1), 16)
  const normDim = normalizeDimensionQuery(dimension)
  const cleanVoltage = String(voltage || '').trim()
  const cleanCategory = String(category || '').trim()
  const validCategories = new Set(['轮系', '车身', '手柄', '电气与电池', '整机设备'])
  const effectiveCategory = validCategories.has(cleanCategory) ? cleanCategory : ''

  const scoreMap = new Map()
  const reasonMap = new Map()

  const addScore = (product, points, reason) => {
    if (!product?.sku) return
    scoreMap.set(product.sku, (scoreMap.get(product.sku) || 0) + points)
    if (reason) {
      const reasons = reasonMap.get(product.sku) || []
      if (!reasons.includes(reason)) reasons.push(reason)
      reasonMap.set(product.sku, reasons)
    }
  }

  // 1. 优先匹配从铭牌/件身上识别出的货号或件号代码
  const codeList = (Array.isArray(detectedCodes) ? detectedCodes : [])
    .map((c) => String(c || '').trim())
    .filter((c) => normalizeSearchCode(c).length >= 3)

  if (codeList.length > 0) {
    const codeEntries = codeList.map((rawCode) => ({
      rawCode,
      normalizedCode: normalizeSearchCode(rawCode),
      requestedQty: 1,
    }))
    const batchRes = matchBatchSkuEntries(list, codeEntries)
    for (const hit of batchRes.matched) {
      addScore(
        hit.product,
        160,
        isEn ? `Code match: ${hit.inputCode}` : `代码命中 ${hit.inputCode}`,
      )
    }
  }

  // 2. 遍历商品进行尺寸、电压与大类精准加权
  for (const product of list) {
    let localPts = 0
    if (normDim && matchesDimensionFilter(product, normDim.raw)) {
      localPts += 95
      addScore(
        product,
        95,
        isEn ? `Size ${normDim.display}mm` : `尺寸匹配 ${normDim.display}mm`,
      )
    }
    if (cleanVoltage && matchesVoltageFilter(product, cleanVoltage)) {
      localPts += 85
      addScore(
        product,
        85,
        isEn ? `Voltage ${cleanVoltage.toUpperCase()}` : `电压匹配 ${cleanVoltage.toUpperCase()}`,
      )
    }
    if (effectiveCategory && product.group === effectiveCategory) {
      // 如果已有尺寸或电压条件，则只给同类加辅助分，避免无条件全类霸榜
      const boost = localPts > 0 || codeList.length > 0 ? 30 : 12
      addScore(
        product,
        boost,
        isEn ? `System: ${translateCategory(effectiveCategory, 'en')}` : `类目：${effectiveCategory}`,
      )
    }
  }

  // 3. 结合关键词与备注，复用既有的自然语言排位函数
  const combinedQuery = [
    ...(Array.isArray(keywords) ? keywords : []),
    notes || '',
    normDim ? normDim.primary : '',
    cleanVoltage,
  ]
    .map((s) => String(s || '').trim())
    .filter(Boolean)
    .join(' ')

  if (combinedQuery) {
    const ranked = rankCandidateProducts(list, {
      question: combinedQuery,
      category: effectiveCategory,
      limit: maxItems * 2,
    })
    ranked.forEach((product, idx) => {
      const rankBoost = Math.max(10, 52 - idx * 3)
      addScore(product, rankBoost, isEn ? 'Keyword relevance' : '关键词相关')
    })
  }

  const bySku = new Map(list.map((p) => [p.sku, p]))
  const sortedSkus = [...scoreMap.entries()]
    .filter(([, score]) => score >= 15)
    .sort((a, b) => {
      if (b[1] !== a[1]) return b[1] - a[1]
      const pa = bySku.get(a[0])
      const pb = bySku.get(b[0])
      return (pb?.images?.length ? 1 : 0) - (pa?.images?.length ? 1 : 0)
    })
    .slice(0, maxItems)

  return sortedSkus.map(([sku, score]) => ({
    product: bySku.get(sku),
    score,
    matchReasons: reasonMap.get(sku) || [],
  }))
}

/**
 * 为旧件拍照/测量尺寸生成官方 WhatsApp 与邮件人工核型链接
 */
export function buildPhotoSourcingLinks({
  dimension = '',
  voltage = '',
  category = '',
  notes = '',
  detectedCodes = [],
  detectedPartType = '',
  lang = 'zh',
} = {}) {
  const isEn = lang === 'en'
  const details = []
  if (detectedPartType) {
    details.push(isEn ? `Suspected Part: ${detectedPartType}` : `初步识别部位：${detectedPartType}`)
  }
  if (category && category !== '未确定') {
    const catLabel = isEn ? translateCategory(category, 'en') : category
    details.push(isEn ? `System Category: ${catLabel}` : `配件系统：${catLabel}`)
  }
  if (Array.isArray(detectedCodes) && detectedCodes.length > 0) {
    details.push(isEn ? `Visible Markings: ${detectedCodes.join(', ')}` : `可见铭牌/钢印号：${detectedCodes.join('、')}`)
  }
  if (dimension) {
    details.push(isEn ? `Measured Size: ${dimension} mm` : `实测尺寸：${dimension} mm`)
  }
  if (voltage) {
    details.push(isEn ? `Voltage: ${voltage}` : `额定电压：${voltage}`)
  }
  if (notes) {
    details.push(isEn ? `Additional Notes: ${notes}` : `补充说明：${notes}`)
  }

  const subject = isEn
    ? '[ATS Photo / Spec Verification] Help Match Replacement Part'
    : '[ATS 旧件照片与尺寸核型] 请求人工协助确认配件型号'

  const bodyLines = isEn
    ? [
        'Part verification request (photo / measured specs):',
        '',
        ...(details.length > 0 ? details : ['(Photo of old part / nameplate attached below.)']),
        '',
        'Please match the SKU and advise unit price and lead time.',
      ]
    : [
        '旧件照片与尺寸核型请求：',
        '',
        ...(details.length > 0 ? details : ['（随附旧件实拍图与整车铭牌照片）']),
        '',
        '请核对对应货号、报价与交期。',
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

function bytesToBase64Url(bytes) {
  if (typeof Buffer !== 'undefined') {
    return Buffer.from(bytes).toString('base64url')
  }
  let binary = ''
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i])
  }
  return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '')
}

function base64UrlToBytes(str) {
  const clean = String(str || '').trim()
  if (!clean) return new Uint8Array(0)
  if (typeof Buffer !== 'undefined') {
    return new Uint8Array(Buffer.from(clean, 'base64url'))
  }
  const padded = clean.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((clean.length + 3) % 4)
  const binary = atob(padded)
  const bytes = new Uint8Array(binary.length)
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i)
  }
  return bytes
}

/**
 * 将当前询价单编码为紧凑的 URL 安全分享串（用于 ?quote=... 一键转发给海外买家或同事）
 */
export function encodeShareableQuoteState({
  items = [],
  quoteMeta = {},
  buyerNote = '',
  quoteLang = 'en',
} = {}) {
  const validItems = (Array.isArray(items) ? items : [])
    .filter((item) => item && item.sku)
    .slice(0, 40)
    .map((item) => {
      const entry = {
        s: String(item.sku).trim(),
        q: Math.max(1, Number(item.qty) || 1),
      }
      if (item.customPrice !== undefined && item.customPrice !== null && String(item.customPrice).trim() !== '') {
        entry.p = String(item.customPrice).trim()
      }
      if (item.lineNote && String(item.lineNote).trim()) {
        entry.n = String(item.lineNote).trim().slice(0, 80)
      }
      return entry
    })

  if (validItems.length === 0) return ''

  const payload = {
    v: 1,
    l: String(quoteLang || 'en').trim().toLowerCase(),
    i: validItems,
  }

  const m = {}
  if (quoteMeta?.customerCompany) m.c = String(quoteMeta.customerCompany).trim().slice(0, 80)
  if (quoteMeta?.destination) m.d = String(quoteMeta.destination).trim().slice(0, 80)
  if (quoteMeta?.paymentTerm) m.t = String(quoteMeta.paymentTerm).trim().slice(0, 80)
  if (quoteMeta?.validityDays !== undefined && quoteMeta?.validityDays !== '') {
    m.v = String(quoteMeta.validityDays).trim().slice(0, 10)
  }
  if (quoteMeta?.shipMode) {
    m.s = String(quoteMeta.shipMode).trim().slice(0, 20)
  }
  if (Object.keys(m).length > 0) payload.m = m

  if (buyerNote && String(buyerNote).trim()) {
    payload.b = String(buyerNote).trim().slice(0, 240)
  }

  const json = JSON.stringify(payload)
  const bytes = new TextEncoder().encode(json)
  return bytesToBase64Url(bytes)
}

/**
 * 解析 URL 中的 ?quote=... 参数，异常或损坏数据时安全返回 null
 */
export function decodeShareableQuoteState(token = '') {
  const raw = String(token || '').trim()
  if (!raw || raw.length > 6000) return null
  try {
    const bytes = base64UrlToBytes(raw)
    if (!bytes.length) return null
    const json = new TextDecoder().decode(bytes)
    const parsed = JSON.parse(json)
    if (!parsed || typeof parsed !== 'object' || !Array.isArray(parsed.i)) return null

    const items = parsed.i
      .filter((entry) => entry && typeof entry.s === 'string' && entry.s.trim())
      .slice(0, 40)
      .map((entry) => ({
        sku: entry.s.trim(),
        qty: Math.max(1, Number(entry.q) || 1),
        customPrice: entry.p !== undefined ? String(entry.p) : '',
        lineNote: entry.n !== undefined ? String(entry.n) : '',
      }))

    if (items.length === 0) return null

    const allowedLangs = new Set(['en', 'zh', 'es', 'de', 'fr', 'ru'])
    const quoteLang = allowedLangs.has(parsed.l) ? parsed.l : 'en'

    return {
      quoteLang,
      items,
      quoteMeta: {
        customerCompany: parsed.m?.c || '',
        destination: parsed.m?.d || '',
        paymentTerm: parsed.m?.t || '',
        validityDays: parsed.m?.v !== undefined ? String(parsed.m.v) : '14',
        shipMode: parsed.m?.s || '',
      },
      buyerNote: parsed.b || '',
    }
  } catch {
    return null
  }
}
