/**
 * ATS 全店 464 条商品 AI 多语言翻译与 WordPress (WPML / Polylang) 导入对照生成辅助模块
 * （纯逻辑函数，前后端与单元测试共用；严禁在无依据情况下编造认证、质保或参数）
 */

import { formatPrice, sanitizeComplianceText } from './siteConfig.js'
import { parseCleanSpecs } from './siteConfig.js'

export const SUPPORTED_TRANSLATION_LANGS = [
  {
    code: 'es',
    labelZh: '西班牙语 (Español)',
    labelEn: 'Spanish (Español)',
    nativeName: 'Español',
    shortBadge: 'ES',
    bcp47: 'es-ES',
  },
  {
    code: 'de',
    labelZh: '德语 (Deutsch)',
    labelEn: 'German (Deutsch)',
    nativeName: 'Deutsch',
    shortBadge: 'DE',
    bcp47: 'de-DE',
  },
  {
    code: 'fr',
    labelZh: '法语 (Français)',
    labelEn: 'French (Français)',
    nativeName: 'Français',
    shortBadge: 'FR',
    bcp47: 'fr-FR',
  },
  {
    code: 'ru',
    labelZh: '俄语 (Русский)',
    labelEn: 'Russian (Русский)',
    nativeName: 'Русский',
    shortBadge: 'RU',
    bcp47: 'ru-RU',
  },
  {
    code: 'zh',
    labelZh: '中文详情精修',
    labelEn: 'Chinese Detail Polish',
    nativeName: '中文 (精修)',
    shortBadge: '中文+',
    bcp47: 'zh-CN',
  },
]

export const TRANSLATABLE_LANG_CODES = SUPPORTED_TRANSLATION_LANGS.map((item) => item.code)

export function getTranslationLangMeta(code = '') {
  const clean = String(code || '').trim().toLowerCase()
  return SUPPORTED_TRANSLATION_LANGS.find((item) => item.code === clean) || null
}

/**
 * 构建提交给 Gemini 的单批商品紧凑输入载荷（先剔除采集源废词与 None 空行）
 */
export function buildTranslationBatchPayload(products = []) {
  return (Array.isArray(products) ? products : [])
    .filter((item) => item && item.sku)
    .map((product) => {
      const cleanedDesc = parseCleanSpecs(product.description || '', 'en')
      const specLines = cleanedDesc.specs
        .slice(0, 12)
        .map((row) => `${row.label}: ${row.value}`)
      if (cleanedDesc.volumePricing) {
        specLines.push(`Volume pricing: ${cleanedDesc.volumePricing}`)
      }
      if (cleanedDesc.notes.length > 0) {
        specLines.push(cleanedDesc.notes.slice(0, 3).join(' | ').slice(0, 220))
      }

      return {
        sku: String(product.sku).trim(),
        cleanTitleEn: sanitizeComplianceText(product.cleanNameEn || product.name || '').slice(0, 140),
        cleanTitleZh: String(product.cleanNameZh || '').slice(0, 120),
        category: String(product.groupEn || product.group || '').trim(),
        subCategory: String(product.subCategory || '').trim(),
        capacity: String(product.capacity || '').trim(),
        material: String(product.material || '').trim(),
        referenceVehicles: Array.isArray(product.vehicles) ? product.vehicles.join(', ') : '',
        shortDescription: sanitizeComplianceText(product.shortDescription || '').slice(0, 320),
        specsText: specLines.join('; ').slice(0, 480),
      }
    })
}

const EXTRA_FORBIDDEN_CERT_RE = /\bCE\s*(?:Certified|Approved|Certificate|Certification)\b/gi

/**
 * 对 Gemini 返回的单条多语言翻译结果做合规校验与数字/SKU 保真清洗
 */
export function sanitizeTranslatedItem(rawItem = {}, sourceProduct = {}, targetLang = 'es') {
  const sku = String(sourceProduct?.sku || rawItem?.sku || '').trim()
  const sanitizeField = (val) => {
    let text = sanitizeComplianceText(String(val || '').trim())
    text = text.replace(EXTRA_FORBIDDEN_CERT_RE, '')
    // 清理多语种可能附带的 .00 装饰尾零（例如 €420.00 / USD 420.00 / $420.00）
    text = text.replace(/(\b\d+)\.00\b/g, '$1')
    text = text.replace(/\s{2,}/g, ' ').trim()
    return text
  }

  let cleanTitle = sanitizeField(rawItem?.cleanTitle)
  if (!cleanTitle) {
    cleanTitle = targetLang === 'zh'
      ? String(sourceProduct?.cleanNameZh || sourceProduct?.cleanNameEn || sku)
      : String(sourceProduct?.cleanNameEn || sourceProduct?.name || sku)
  }

  const shortSummary = sanitizeField(rawItem?.shortSummary)
  const specNotes = sanitizeField(rawItem?.specNotes)

  return {
    sku,
    lang: targetLang,
    cleanTitle,
    shortSummary,
    specNotes,
    hasUnverifiedCe: Boolean(sourceProduct?.hasUnverifiedCe),
    translatedAt: rawItem?.translatedAt || new Date().toISOString(),
    model: rawItem?.model || 'gemini-4-hydrogen',
  }
}

function escapeCsvCell(value) {
  return `"${String(value ?? '').replace(/"/g, '""')}"`
}

/**
 * 导出 WordPress (WPML / Polylang / WooCommerce) 多语言对照导入 CSV（带 UTF-8 BOM）
 */
export function buildMultilingualCsvExport(products = [], translationsForLang = {}, targetLang = 'es') {
  const langMeta = getTranslationLangMeta(targetLang)
  const langLabel = langMeta ? langMeta.nativeName : targetLang

  const header = [
    'SKU',
    '治理后英文分类 (Product Category)',
    '清洗后规范英文标题 (EN Base)',
    '中文品名 (ZH Base)',
    '目标语言 (Target Lang)',
    'AI 翻译标题 (Translated Title)',
    'AI 翻译简介 (Short Description)',
    'AI 翻译规格摘要 (Technical Specs)',
    '参考零售价 (USD)',
    '待核实CE标记',
    '翻译状态',
  ].join(',')

  const lines = (Array.isArray(products) ? products : []).map((product) => {
    const entry = translationsForLang?.[product.sku] || null
    return [
      product.sku,
      product.groupEn || product.group || '',
      product.cleanNameEn || product.name || '',
      product.cleanNameZh || '',
      langLabel,
      entry?.cleanTitle || '',
      entry?.shortSummary || '',
      entry?.specNotes || '',
      product.price > 0 ? formatPrice(product.price, '') : '',
      product.hasUnverifiedCe ? '含待核实CE' : '',
      entry ? `已翻译 (${entry.model || 'gemini'})` : '未翻译',
    ]
      .map(escapeCsvCell)
      .join(',')
  })

  return '\uFEFF' + [header, ...lines].join('\r\n')
}

/**
 * 将 @google/genai 抛出的错误解析为可读的中文/英文提示（绝不用假数据掩盖 API 错误）
 */
export function formatGeminiApiError(err) {
  let rawMessage = String(err?.message || err || '').trim()
  let status = Number(err?.statusCode || err?.status) || 500
  let apiStatus = ''

  if (rawMessage.startsWith('{')) {
    try {
      const parsed = JSON.parse(rawMessage)
      const inner = parsed?.error || parsed
      if (inner?.code) status = Number(inner.code) || status
      if (inner?.status) apiStatus = String(inner.status)
      if (inner?.message) rawMessage = String(inner.message)
    } catch {
      // Keep original message
    }
  }

  if (status === 403 || apiStatus === 'PERMISSION_DENIED' || status === 400 || apiStatus === 'API_KEY_INVALID') {
    return {
      status,
      message: `Gemini API 权限或密钥校验未通过 (${apiStatus || status})：请在右侧「Settings > Secrets」中检查或切换有效的 GEMINI_API_KEY（若当前项目未开通免费额度，请选择已启用计费的密钥）。原始提示：${rawMessage}`,
    }
  }

  if (status === 429 || apiStatus === 'RESOURCE_EXHAUSTED') {
    return {
      status: 429,
      message: `Gemini API 配额或频率已达上限 (429)：请稍后重试，或在「Settings > Secrets」切换更高配额密钥。原始提示：${rawMessage}`,
    }
  }

  return {
    status: status >= 400 && status < 600 ? status : 500,
    message: rawMessage || 'AI 翻译请求失败，请检查 Settings > Secrets 中的 GEMINI_API_KEY 状态。',
  }
}

