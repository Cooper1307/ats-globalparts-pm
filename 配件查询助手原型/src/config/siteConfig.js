// 站点与合规配置模块（前后端共用，并为第二阶段升级独立站/PWA预留统一配置出口）

export const OFFICIAL_CONTACT = {
  companyCn: '武汉艾特斯进出口贸易有限公司',
  companyEn: 'ATS INTERNATIONAL TRADING',
  email: 'maxtan@atstrading.cn',
  whatsappDisplay: '+86 152 8265 1307',
  whatsappNumber: '8615282651307',
}

// 禁用绝对化表述正则（硬约束第 2 条）
const FORBIDDEN_PATTERNS = [
  [/100%\s*compatible/gi, 'reference match'],
  [/\bguaranteed\b/gi, 'subject to confirmation'],
  [/\bzero\s*risk\b/gi, 'standard trade terms'],
  [/\bfully\s*tested\b/gi, 'inspected per batch'],
]

/**
 * 金额格式化（硬约束第 3 条）：
 * - 金额不写装饰性零尾（420 不写 420.00），有实际小数照写（如 98.58、1.77）
 * - 缺价商品（0 或空）显示「价格待确认」（或英文 Price to be confirmed）
 */
export function formatPrice(value, fallback = '价格待确认') {
  const amount = Number(value)
  if (!Number.isFinite(amount) || amount <= 0) {
    return fallback
  }
  const rounded = Number(amount.toFixed(2))
  return `$${rounded}`
}

/**
 * 识别提问语言：包含中文字符则按中文回复，否则按英文/对应外语回复
 */
export function detectQuestionLang(text = '') {
  const str = String(text || '').trim()
  if (/[\u4e00-\u9fff]/.test(str)) return 'zh'
  return 'en'
}

/**
 * 清理绝对化承诺词与金额装饰性 .00 零尾
 */
export function sanitizeComplianceText(text = '') {
  let output = String(text || '')
  for (const [pattern, replacement] of FORBIDDEN_PATTERNS) {
    output = output.replace(pattern, replacement)
  }
  // 将 $420.00 这类装饰性零尾规范为 $420，保留 $98.58 / $98.50 -> $98.5
  output = output.replace(/\$(\d+)\.00\b/g, '$$$1')
  output = output.replace(/\$(\d+\.\d)0\b/g, '$$$1')
  return output
}

/**
 * 生成带货号（SKU）的官方询价链接（邮件 mailto + WhatsApp wa.me）
 */
export function buildInquiryLinks({
  skus = [],
  productName = '',
  question = '',
  lang = 'zh',
} = {}) {
  const cleanSkus = [...new Set(
    (Array.isArray(skus) ? skus : [skus])
      .map((s) => String(s || '').trim())
      .filter(Boolean),
  )]
  const skuLabel = cleanSkus.length > 0 ? cleanSkus.join(', ') : (lang === 'zh' ? '待确认货号' : 'SKU TBD')

  const subject = lang === 'zh'
    ? `[ATS 配件询价] 货号: ${skuLabel}${productName ? ` - ${productName.slice(0, 40)}` : ''}`
    : `[ATS Parts Inquiry] SKU: ${skuLabel}${productName ? ` - ${productName.slice(0, 40)}` : ''}`

  const lines = lang === 'zh'
    ? [
        '您好 ATS 团队，',
        `我想咨询以下商品的适配性、报价与交期：`,
        `- 咨询货号 (SKU)：${skuLabel}`,
        productName ? `- 商品名称：${productName}` : '',
        question ? `- 咨询问题：${question}` : '',
        '请协助人工确认并回复，谢谢！',
      ].filter(Boolean)
    : [
        'Hello ATS Team,',
        'I would like to inquire about fitment verification, pricing, and lead time for:',
        `- SKU(s): ${skuLabel}`,
        productName ? `- Part Name: ${productName}` : '',
        question ? `- Question: ${question}` : '',
        'Please help confirm. Thank you!',
      ].filter(Boolean)

  const summaryText = lines.join('\n')
  const whatsappUrl = `https://wa.me/${OFFICIAL_CONTACT.whatsappNumber}?text=${encodeURIComponent(summaryText)}`
  const mailtoUrl = `mailto:${OFFICIAL_CONTACT.email}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(summaryText)}`

  return {
    email: OFFICIAL_CONTACT.email,
    whatsapp: OFFICIAL_CONTACT.whatsappDisplay,
    skus: cleanSkus,
    subject,
    summaryText,
    whatsappUrl,
    mailtoUrl,
  }
}

/**
 * 确保每条答询固定以「建议询价」（跟随提问语言）及官方联系方式收尾
 */
export function ensureClosingLine(answer = '', lang = 'zh', skus = []) {
  const cleaned = sanitizeComplianceText(answer).trim()
  const skuText = Array.isArray(skus) && skus.length > 0 ? skus.slice(0, 5).join(', ') : ''

  if (lang === 'zh') {
    const footer = [
      '建议询价：以上信息仅基于商品 CSV 现有数据整理（车型为标题文字参考匹配，非精确适配承诺；具体适配性、实时报价、库存与交期均待人工确认）。',
      skuText ? `请携带货号（${skuText}）联系我们获取人工核对与正式报价：` : '请联系我们获取人工核对与正式报价：',
      `• 官方邮箱：${OFFICIAL_CONTACT.email}`,
      `• 官方 WhatsApp：${OFFICIAL_CONTACT.whatsappDisplay}`,
    ].join('\n')

    if (cleaned.includes('建议询价') && cleaned.includes(OFFICIAL_CONTACT.email) && cleaned.includes(OFFICIAL_CONTACT.whatsappDisplay)) {
      return cleaned
    }
    return `${cleaned}\n\n${footer}`
  }

  const footerEn = [
    'Inquiry Recommended (建议询价): The information above is based solely on existing CSV records (vehicle types are reference matches from product titles; exact fitment, final pricing, stock, and lead time are to be confirmed by our team).',
    skuText ? `Please share SKU(s) (${skuText}) with our official team for manual verification and quotation:` : 'Please contact our official team for manual verification and quotation:',
    `• Official Email: ${OFFICIAL_CONTACT.email}`,
    `• Official WhatsApp: ${OFFICIAL_CONTACT.whatsappDisplay}`,
  ].join('\n')

  if (cleaned.includes(OFFICIAL_CONTACT.email) && cleaned.includes(OFFICIAL_CONTACT.whatsappDisplay)) {
    return cleaned
  }
  return `${cleaned}\n\n${footerEn}`
}

// 中英文常见配件同义词扩展表，辅助自然语言找件
const SYNONYM_GROUPS = [
  ['轮', '轮系', '承重轮', '承载轮', '驱动轮', '平衡轮', '聚氨酯', '脚轮', 'wheel', 'wheels', 'caster', 'roller', 'pu', 'polyurethane', 'tire', 'tyre'],
  ['叉车', 'forklift', 'fork lift'],
  ['电动托盘车', '托盘车', '搬运车', '地牛', '堆高车', 'pallet', 'pallet truck', 'stacker', 'trolley', 'hand truck'],
  ['手柄', '舵柄', '操作柄', 'handle', 'tiller', 'control pod'],
  ['控制器', '电控', '主板', '模块', '电气', '开关', '接触器', '电机', '电池', '充电器', 'controller', 'curtis', 'contactor', 'switch', 'motor', 'battery', 'charger', 'sensor'],
  ['滤芯', '滤清器', '过滤器', '液压', '油缸', '密封', 'filter', 'hydraulic', 'cylinder', 'seal', 'pump'],
  ['货叉', '车架', '车身', '护顶架', 'fork', 'frame', 'chassis', 'mast', 'bracket'],
  ['挖掘机', 'excavator', 'digger'],
  ['装载机', 'loader'],
  ['高空作业车', '升降平台', '剪叉', 'aerial', 'scissor lift', 'boom lift'],
  ['牵引车', 'tow tractor', 'tug'],
]

function extractQueryTokens(question = '') {
  const lower = String(question || '').toLowerCase()
  const rawTokens = lower
    .replace(/[？?！!，,。、；;：:（）()【】[\]"'“”‘’]/g, ' ')
    .split(/\s+/)
    .filter((t) => t.length >= 2)

  // 提取常见中文关键词与英文词
  const keywords = new Set(rawTokens)
  for (const group of SYNONYM_GROUPS) {
    if (group.some((term) => lower.includes(term))) {
      for (const term of group) keywords.add(term)
    }
  }
  // 提取载重词如 1.5t, 2t, 2.5t, 3t, 2000kg
  const capMatches = lower.match(/\d+(?:\.\d+)?\s*(?:t|ton|kg|吨)/gi) || []
  for (const m of capMatches) {
    keywords.add(m.replace(/\s+/g, ''))
  }
  return [...keywords]
}

/**
 * 从 464 条商品中检索最相关的候选商品供 Gemini 答询与前端推荐展示
 */
export function rankCandidateProducts(
  products = [],
  { question = '', sku = '', category = '', vehicle = '', limit = 8 } = {},
) {
  const cleanSku = String(sku || '').trim()
  const lowerQuestion = String(question || '').trim().toLowerCase()
  const tokens = extractQueryTokens(question)

  let exactProduct = null
  if (cleanSku) {
    exactProduct = products.find((p) => p.sku.toLowerCase() === cleanSku.toLowerCase()) || null
  }

  const scored = []
  for (const product of products) {
    if (exactProduct && product.sku === exactProduct.sku) continue

    let score = 0
    const skuLower = product.sku.toLowerCase()
    const nameLower = product.name.toLowerCase()
    const origLower = (product.originalTitle || '').toLowerCase()
    const groupLower = (product.group || '').toLowerCase()
    const catLower = (product.categories || '').toLowerCase()
    const capLower = (product.capacity || '').toLowerCase().replace(/\s+/g, '')
    const vehText = (product.vehicles || []).join(' ').toLowerCase()
    const fullText = product.searchText || [
      skuLower, nameLower, origLower, catLower, capLower, vehText,
      (product.shortDescription || '').toLowerCase(),
      (product.description || '').toLowerCase(),
    ].join(' ')

    // 如果问题中直接提到了某个 SKU
    if (skuLower && lowerQuestion.includes(skuLower)) {
      score += 100
    }

    // 传入的筛选上下文加分
    if (category && product.group === category) score += 20
    if (vehicle && (product.vehicles || []).includes(vehicle)) score += 20

    // 如果指定了当前查看的单件，同分类或同车型商品给予关联加分
    if (exactProduct) {
      if (product.group === exactProduct.group) score += 12
      if (exactProduct.capacity && product.capacity === exactProduct.capacity) score += 8
    }

    for (const token of tokens) {
      if (skuLower === token) score += 80
      else if (skuLower.includes(token) && token.length >= 3) score += 35

      if (groupLower.includes(token)) score += 18
      if (vehText.includes(token)) score += 16
      if (capLower && capLower === token) score += 22
      if (nameLower.includes(token)) score += 12
      if (origLower.includes(token)) score += 12
      if (catLower.includes(token)) score += 8
      else if (fullText.includes(token)) score += 4
    }

    if (score > 0) {
      scored.push({ product, score })
    }
  }

  scored.sort((a, b) => b.score - a.score || a.product.id - b.product.id)

  const selected = []
  if (exactProduct) {
    selected.push(exactProduct)
  }
  for (const item of scored) {
    if (selected.length >= limit) break
    selected.push(item.product)
  }

  // 如果没有任何词命中（例如非常宽泛的提问），提供各主分类代表件以便诚实说明目录范围
  if (selected.length === 0 && products.length > 0) {
    const seenGroups = new Set()
    for (const p of products) {
      if (!seenGroups.has(p.group)) {
        seenGroups.add(p.group)
        selected.push(p)
      }
      if (selected.length >= Math.min(limit, 6)) break
    }
  }

  return selected
}

/**
 * 基于 CSV 候选商品生成严格合规模板回复（当 Gemini 配额/账单受限时作为可靠降级，确保 100% 真实数据不中断答询）
 */
export function buildCsvGroundedAnswer(
  candidates = [],
  { question = '', sku = '', lang = 'zh', totalCount = 464 } = {},
) {
  const top = candidates.slice(0, 5)
  const skus = top.map((item) => item.sku)

  if (lang === 'zh') {
    if (top.length === 0) {
      return ensureClosingLine(
        `根据您在 ${totalCount} 条商品 CSV 中的提问「${question}」，暂未检索到直接匹配的货号。具体型号适配性、价格与交期均待人工确认。`,
        'zh',
        [],
      )
    }

    const header = sku
      ? `已为您核对 CSV 中货号 **${sku}** 及关联商品的真实记录（共检索出 ${candidates.length} 件相关候选）：`
      : `根据您的提问「${question}」，从全店 ${totalCount} 条商品 CSV 中为您检索到以下匹配度最高的候选货号：`

    const itemsText = top.map((item, idx) => {
      const priceStr = formatPrice(item.price, '价格待确认')
      const vehicleStr = item.vehicles?.length
        ? `${item.vehicles.join('、')}（标题文字参考匹配，非精确适配）`
        : '未识别（待人工确认）'
      const capStr = item.capacity || '待人工确认'
      const matStr = item.material || '待人工确认'
      const brief = item.shortDescription || item.originalTitle || ''
      return [
        `${idx + 1}. 货号 (SKU)：${item.sku}｜分类：${item.categories || item.group || '未分类'}`,
        `   - 商品名称：${item.name}`,
        brief ? `   - 简述/原标题：${brief.slice(0, 120)}` : '',
        `   - 零售价：${priceStr}｜载重：${capStr}｜材质：${matStr}`,
        `   - 参考车型：${vehicleStr}`,
        `   - 现货与交期：待人工确认`,
      ].filter(Boolean).join('\n')
    }).join('\n\n')

    return ensureClosingLine(`${header}\n\n${itemsText}`, 'zh', skus)
  }

  if (top.length === 0) {
    return ensureClosingLine(
      `Based on the ${totalCount} CSV product records, no direct match was found for "${question}". Exact fitment, pricing, and lead time are to be confirmed by our team.`,
      'en',
      [],
    )
  }

  const headerEn = sku
    ? `Here are the recorded CSV details for SKU **${sku}** and related items (${candidates.length} candidates matched):`
    : `Based on your query "${question}", here are the closest matching SKU records from our ${totalCount} CSV catalog items:`

  const itemsTextEn = top.map((item, idx) => {
    const priceStr = formatPrice(item.price, 'Price to be confirmed (价格待确认)')
    const vehicleStr = item.vehicles?.length
      ? `${item.vehicles.join(', ')} (reference match from title only, not exact fitment)`
      : 'Not specified (to be confirmed by our team)'
    const capStr = item.capacity || 'To be confirmed by our team'
    const matStr = item.material || 'To be confirmed by our team'
    return [
      `${idx + 1}. SKU: ${item.sku} | Category: ${item.categories || item.group || 'Uncategorized'}`,
      `   - Name: ${item.name}`,
      `   - Price: ${priceStr} | Capacity: ${capStr} | Material: ${matStr}`,
      `   - Reference Vehicle: ${vehicleStr}`,
      `   - Stock & Lead Time: To be confirmed by our team`,
    ].join('\n')
  }).join('\n\n')

  return ensureClosingLine(`${headerEn}\n\n${itemsTextEn}`, 'en', skus)
}

export {
  GOVERNED_VEHICLES as VEHICLE_SHOWCASE,
  GOVERNED_CATEGORIES as CATEGORY_SHOWCASE,
} from './categoryGovernance.js'

/**
 * 生成多件商品「批量询价篮」的官方邮件与 WhatsApp 链接
 */
export function buildBatchInquiryLinks({
  items = [],
  buyerNote = '',
  lang = 'zh',
} = {}) {
  const validItems = (Array.isArray(items) ? items : []).filter((item) => item && item.sku)
  const skus = validItems.map((item) => String(item.sku).trim())
  const totalQty = validItems.reduce((sum, item) => sum + (Number(item.qty) || 1), 0)

  if (validItems.length === 0) {
    return buildInquiryLinks({ skus: [], question: buyerNote, lang })
  }

  const skuSummary = skus.slice(0, 4).join(', ') + (skus.length > 4 ? ` (+${skus.length - 4})` : '')
  const subject = lang === 'zh'
    ? `[ATS 批量询价单] 共 ${validItems.length} 种配件 (${totalQty} 件) - ${skuSummary}`
    : `[ATS Batch RFQ] ${validItems.length} Part(s) (${totalQty} pcs) - ${skuSummary}`

  const itemLines = validItems.map((item, idx) => {
    const qty = Math.max(1, Number(item.qty) || 1)
    const priceText = formatPrice(item.price, lang === 'zh' ? '价格待确认' : 'Price TBD')
    const displayName = lang === 'en'
      ? (item.cleanNameEn || item.name || '')
      : (item.cleanNameZh || item.cleanNameEn || item.name || '')
    return lang === 'zh'
      ? `${idx + 1}. 货号(SKU): ${item.sku} | 数量: ${qty} | 参考单价: ${priceText} | 名称: ${String(displayName).slice(0, 65)}`
      : `${idx + 1}. SKU: ${item.sku} | Qty: ${qty} | Ref Price: ${priceText} | Name: ${String(displayName).slice(0, 65)}`
  })

  const lines = lang === 'zh'
    ? [
        '您好 ATS 外贸团队，',
        `我通过 ATS 配件查询独立站整理了以下批量询价清单（共 ${validItems.length} 种货号，合计 ${totalQty} 件）：`,
        '',
        ...itemLines,
        buyerNote ? `\n补充说明/设备铭牌信息：${buyerNote}` : '',
        '\n请协助人工核对精确适配性、阶梯报价、库存及交期，谢谢！',
      ].filter(Boolean)
    : [
        'Hello ATS Team,',
        `I have prepared the following batch inquiry list via ATS Global Parts (${validItems.length} SKUs, ${totalQty} pcs total):`,
        '',
        ...itemLines,
        buyerNote ? `\nBuyer Note / Equipment Model: ${buyerNote}` : '',
        '\nPlease help verify exact fitment, volume pricing, stock, and lead time. Thank you!',
      ].filter(Boolean)

  const summaryText = lines.join('\n')
  const whatsappUrl = `https://wa.me/${OFFICIAL_CONTACT.whatsappNumber}?text=${encodeURIComponent(summaryText)}`
  const mailtoUrl = `mailto:${OFFICIAL_CONTACT.email}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(summaryText)}`

  return {
    email: OFFICIAL_CONTACT.email,
    whatsapp: OFFICIAL_CONTACT.whatsappDisplay,
    skus,
    totalItems: validItems.length,
    totalQty,
    subject,
    summaryText,
    whatsappUrl,
    mailtoUrl,
  }
}

/**
 * 件号/货号归一化（二期：忽略连字符、空格、斜杠、下划线，使 TZ09D075 命中 TZ09-D075、kt620 命中 kt 620）
 */
export function normalizeSearchCode(value = '') {
  return String(value || '')
    .toLowerCase()
    .replace(/[-_\s/.,·+*()[\]【】（）]+/g, '')
}

/**
 * 判断单件商品是否命中搜索词（支持原词包含 + 连字符/空格归一化件号匹配 + 多词组合匹配）
 */
export function matchesProductQuery(product, rawQuery = '') {
  const clean = String(rawQuery || '').trim().toLowerCase()
  if (!clean) return true

  const searchText = String(product?.searchText || [
    product?.sku,
    product?.name,
    product?.originalTitle,
    product?.group,
    product?.subCategory,
  ].join(' ')).toLowerCase()

  if (searchText.includes(clean)) return true

  // 归一化件号比对（如输入 "kt620" 命中 SKU "kt 620"；输入 "tz09d075" 命中标题中的 "TZ09-D075"）
  const normQuery = normalizeSearchCode(clean)
  if (normQuery.length >= 3) {
    const normCodePool = product?.normalizedSearchText || normalizeSearchCode(
      `${product?.sku || ''} ${product?.name || ''} ${product?.originalTitle || ''}`,
    )
    if (normCodePool.includes(normQuery)) return true
  }

  // 多词拆分匹配（例如输入 "forklift wheel" 或 "电动托盘车 承重轮"）
  const tokens = clean.split(/\s+/).filter(Boolean)
  if (tokens.length > 1) {
    return tokens.every((token) => {
      if (searchText.includes(token)) return true
      const normToken = normalizeSearchCode(token)
      if (normToken.length >= 3) {
        const normPool = product?.normalizedSearchText || normalizeSearchCode(
          `${product?.sku || ''} ${product?.name || ''} ${product?.originalTitle || ''}`,
        )
        return normPool.includes(normToken)
      }
      return false
    })
  }

  return false
}

/**
 * 配件 ⇄ 整机双向反链引流（四期：看配件推荐适配整机，看整机推荐配套易损件）
 */
export function findCrossLinkedProducts(products = [], targetProduct = null, limit = 4) {
  if (!targetProduct || !Array.isArray(products) || products.length === 0) {
    return { mode: 'none', titleCn: '', titleEn: '', items: [] }
  }

  const isMachine = targetProduct.group === '整机设备'
  const targetVehicles = new Set(targetProduct.vehicles || [])
  const targetCap = String(targetProduct.capacity || '').toLowerCase().replace(/\s+/g, '')

  // 如果当前是配件 -> 推荐「整机设备」（配件反链整机引流）
  // 如果当前是整机 -> 推荐「轮系 / 电气与电池 / 车身 / 手柄」（整机配套常用易损配件）
  const candidates = products.filter((item) => {
    if (item.sku === targetProduct.sku) return false
    return isMachine ? item.group !== '整机设备' : item.group === '整机设备'
  })

  const scored = candidates.map((item) => {
    let score = 0
    const sharedVehicles = (item.vehicles || []).filter((v) => targetVehicles.has(v)).length
    score += sharedVehicles * 25

    const itemCap = String(item.capacity || '').toLowerCase().replace(/\s+/g, '')
    if (targetCap && itemCap && targetCap === itemCap) {
      score += 15
    }

    if (item.price > 0) score += 3
    return { item, score }
  })

  scored.sort((a, b) => b.score - a.score || a.item.id - b.item.id)

  const selected = []
  if (isMachine) {
    // 整机配配件时，优先从不同配件大类（轮系、电气与电池、手柄、车身）各挑代表件，组合更全面
    const seenGroups = new Set()
    for (const entry of scored) {
      if (selected.length >= limit) break
      if (!seenGroups.has(entry.item.group)) {
        seenGroups.add(entry.item.group)
        selected.push(entry.item)
      }
    }
  }

  for (const entry of scored) {
    if (selected.length >= limit) break
    if (!selected.some((s) => s.sku === entry.item.sku)) {
      selected.push(entry.item)
    }
  }

  return {
    mode: isMachine ? 'machine-to-parts' : 'part-to-machines',
    titleCn: isMachine
      ? '该机型配套常用维保配件（整机关联配件）'
      : '适配该配件的主力整机设备（配件反链整机引流）',
    titleEn: isMachine
      ? 'Compatible Maintenance & Spare Parts for This Machine'
      : 'Recommended Complete Machines for This Part (Cross-Link)',
    items: selected,
  }
}

/**
 * 搜不到时的「Find More · 站内智能寻源与相近推荐」兜底引擎（二期：不跳出本站、无外链版权风险、直接转化询盘）
 */
export function buildFindMoreFallback(
  products = [],
  { query = '', category = '', vehicle = '', lang = 'zh', limit = 6 } = {},
) {
  const cleanQuery = String(query || '').trim()
  const suggestions = rankCandidateProducts(products, {
    question: cleanQuery,
    category,
    vehicle,
    limit,
  })

  const customInquiry = buildInquiryLinks({
    skus: [`未收录件号/寻源: ${cleanQuery || '待提供'}`],
    productName: category ? `目标分类: ${category}` : '',
    question: lang === 'zh'
      ? `我在站内搜索「${cleanQuery}」未找到直接收录记录，请协助人工寻源或推荐可替代型号（参考车种：${vehicle || '不限'}）。`
      : `I searched for "${cleanQuery}" on the site and need manual sourcing or an equivalent replacement part (Vehicle: ${vehicle || 'Any'}).`,
    lang,
  })

  return {
    query: cleanQuery,
    suggestions,
    customInquiry,
  }
}

/**
 * 生成单件商品的 Schema.org Product JSON-LD 结构化数据（四期：养谷歌收录与 SKU/MPN 搜索展现）
 */
export function buildProductJsonLd(product, siteOrigin = 'https://atsglobalparts.com') {
  if (!product?.sku) return null
  const cleanName = sanitizeComplianceText(product.name || product.sku)
  const cleanDesc = sanitizeComplianceText(
    product.shortDescription || product.description || `${cleanName} - SKU ${product.sku}`,
  ).slice(0, 300)

  const jsonLd = {
    '@context': 'https://schema.org',
    '@type': 'Product',
    sku: product.sku,
    mpn: product.sku,
    name: cleanName,
    description: cleanDesc,
    category: product.categories || product.group || 'Industrial Parts',
    brand: {
      '@type': 'Brand',
      name: OFFICIAL_CONTACT.companyEn,
    },
    url: `${siteOrigin.replace(/\/$/, '')}/?sku=${encodeURIComponent(product.sku)}`,
  }

  if (Array.isArray(product.images) && product.images.length > 0) {
    jsonLd.image = product.images.slice(0, 3)
  }

  if (Number(product.price) > 0) {
    jsonLd.offers = {
      '@type': 'Offer',
      priceCurrency: 'USD',
      price: String(Number(Number(product.price).toFixed(2))),
      availability: product.inStock
        ? 'https://schema.org/InStock'
        : 'https://schema.org/PreOrder',
      seller: {
        '@type': 'Organization',
        name: OFFICIAL_CONTACT.companyEn,
      },
    }
  }

  return jsonLd
}

const CATEGORY_EN_MAP = {
  '整机设备': 'Complete Machines',
  '轮系': 'Wheels & Castors',
  '电气与电池': 'Electrical & Batteries',
  '车身': 'Body & Frame Parts',
  '手柄': 'Controls & Switches',
  '未分类': 'Uncategorized',
  '密封件包': 'Seal Kits',
  '操纵开关': 'Control Switches',
}

const SUBCATEGORY_EN_MAP = {
  '叉车、堆高车与托盘搬运车': 'Forklifts, Stackers & Pallet Trucks',
  '剪叉升降平台、起重与高空设备': 'Scissor Lifts, Cranes & Aerial Platforms',
  '油桶搬运车、平板手推车与工位器具': 'Drum Handlers, Platform Carts & Dollies',
  '工业仓储货架与仓储盘点终端': 'Industrial Racks & Warehouse Terminals',
  '搬运整机、升降平台与仓储设备': 'Material Handling & Lifting Equipment',
}

const VEHICLE_EN_MAP = {
  '叉车': 'Forklifts',
  '电动托盘车': 'Electric Pallet Trucks',
  '电动堆高车': 'Pallet Stackers',
  '搬运车': 'Hand & Platform Trucks',
  '高空作业车': 'Scissor Lifts & Aerial',
}

export function translateCategory(name = '', lang = 'zh') {
  const raw = String(name || '').trim()
  if (!raw) return ''
  if (lang !== 'en') return raw
  if (CATEGORY_EN_MAP[raw]) return CATEGORY_EN_MAP[raw]
  if (raw.includes('>')) {
    return raw
      .split('>')
      .map((part) => translateCategory(part.trim(), 'en'))
      .join(' > ')
  }
  return raw
}

export function translateSubCategory(name = '', lang = 'zh') {
  const raw = String(name || '').trim()
  if (!raw) return lang === 'en' ? 'General' : '未细分'
  const match = raw.match(/^(.+?)\s*\((.+)\)$/)
  if (match) {
    return lang === 'en' ? match[2].trim() : match[1].trim()
  }
  if (lang === 'en') {
    return SUBCATEGORY_EN_MAP[raw] || raw
  }
  return raw
}

export function translateVehicle(name = '', lang = 'zh') {
  const raw = String(name || '').trim()
  if (!raw) return ''
  if (lang !== 'en') return raw
  return VEHICLE_EN_MAP[raw] || raw
}

export function translateCapacity(cap = '', lang = 'zh') {
  const raw = String(cap || '').trim()
  if (!raw) return ''
  if (lang !== 'en') return raw
  return raw
    .replace(/吨/g, 'T')
    .replace(/公斤|千克/g, 'kg')
    .replace(/米/g, 'm')
}

export function formatPriceByLang(value, lang = 'zh') {
  return formatPrice(value, lang === 'en' ? 'Price on Request' : '价格待确认')
}

const SPEC_KEY_ZH_MAP = {
  'Condition': '产品状态',
  'Place of Origin': '产地',
  'Model Number': '型号 / 件号',
  'Brand Name': '品牌',
  'Warranty': '质保说明',
  'Operating Mode': '操作方式',
  'Drive Type': '驱动方式',
  'Forklift Tyre': '轮胎类型',
  'Fork height,lowered': '货叉低位高度 (mm)',
  'Fork Length': '货叉长度 (mm)',
  'Fork Specifications( L*W*H)': '货叉规格 (长×宽×高)',
  'Load centre distance': '载荷中心距 (mm)',
  'Self-weight': '整机自重 (kg)',
  'Forklift Battery Type': '电池类型',
  'Side Shifter': '侧移器',
  'Material': '材质',
  'Type': '类型',
  'Application': '适用场景',
}

/**
 * 清洗商品详情里的原始属性文本：
 * - 自动过滤值为 None / N/A / null 的空白废行（消除采集源机械感）
 * - 提取阶梯批发价（Volume pricing）并去除 .00 装饰性尾零
 * - 在中文模式下自动将常见英文属性名转为中文
 */
export function parseCleanSpecs(description = '', lang = 'zh') {
  const rawLines = String(description || '')
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)

  const specs = []
  const notes = []
  let volumePricing = ''

  for (const rawLine of rawLines) {
    const line = sanitizeComplianceText(rawLine)
    if (!line) continue

    const volMatch = line.match(/^(?:Volume pricing|阶梯报价|批发价)\s*[—\-:]\s*(.+)$/i)
    if (volMatch) {
      volumePricing = volMatch[1].trim().replace(/(\b\d+)\.00\b/g, '$1')
      continue
    }

    const kvMatch = line.match(/^([^:：]{1,42})[:：]\s*(.+)$/)
    if (kvMatch) {
      const rawKey = kvMatch[1].trim()
      const rawVal = kvMatch[2].trim().replace(/(\b\d+)\.00\b/g, '$1')
      if (/^(none|n\/a|null|undefined|-|--|tbd|无|暂无)$/i.test(rawVal)) {
        continue
      }
      // 避免未拍板的采集源保修承诺直接混入规范参数
      if (/^warranty$/i.test(rawKey)) {
        continue
      }
      const label = lang === 'zh' ? (SPEC_KEY_ZH_MAP[rawKey] || rawKey) : rawKey
      let value = rawVal
      if (lang === 'zh') {
        if (/^new$/i.test(rawVal)) value = '全新 (New)'
        else if (/^china$/i.test(rawVal)) value = '中国 (China)'
        else if (/^rubber$/i.test(rawVal)) value = '橡胶 (Rubber)'
        else if (/^ride-on$/i.test(rawVal)) value = '座驾式 (Ride-on)'
      } else if (/^[a-z]+$/.test(rawVal)) {
        value = rawVal.charAt(0).toUpperCase() + rawVal.slice(1)
      }
      specs.push({ label, value })
    } else {
      notes.push(line)
    }
  }

  return {
    specs,
    volumePricing,
    notes,
  }
}

/**
 * 载重筛选按数值比较：2 T / 2000kg / 2t 视同，避免归一后筛选结果减少。
 * 解析失败时退回去空格小写精确匹配（如 "待确认"）。
 */
export function capacityKey(value) {
  const s = String(value || '').toLowerCase().replace(/\s+/g, '')
  const m = s.match(/^([\d.]+)(kg|t|tons?)$/)
  if (!m) return s
  const n = Number(m[1])
  if (!Number.isFinite(n)) return s
  return String(m[2] === 'kg' ? n : n * 1000)
}

export function capacityMatches(productCapacity, wanted) {
  if (!wanted) return true
  return capacityKey(productCapacity) === capacityKey(wanted)
}
