/**
 * 本地询价单导出（CSV + 打印级 PDF 数据模型）与 WordPress 主站上线交付脚本生成模块
 */

import { OFFICIAL_CONTACT, formatPrice } from './siteConfig.js'

function escapeCsvCell(value) {
  return `"${String(value ?? '').replace(/"/g, '""')}"`
}

export function getDisplayProductName(product, lang = 'zh') {
  if (!product) return ''
  if (lang === 'en') {
    return product.cleanNameEn || product.name || product.sku || ''
  }
  return product.cleanNameZh || product.cleanNameEn || product.name || product.sku || ''
}

/**
 * 构建报价单汇总数据结构（供 CSV 导出和打印级 PDF 报价单共同使用）
 */
export function buildPrintableQuoteData({
  items = [],
  quoteMeta = {},
  buyerNote = '',
  lang = 'zh',
  todayStr = new Date().toISOString().slice(0, 10),
} = {}) {
  const validItems = (Array.isArray(items) ? items : []).filter((item) => item && item.sku)
  let totalQty = 0
  let knownAmount = 0
  let unpricedCount = 0

  const rows = validItems.map((item, idx) => {
    const qty = Math.max(1, Number(item.qty) || 1)
    const unitPrice = Number(item.price || 0)
    totalQty += qty
    const hasPrice = Number.isFinite(unitPrice) && unitPrice > 0
    if (hasPrice) {
      knownAmount += unitPrice * qty
    } else {
      unpricedCount += 1
    }
    const lineAmount = hasPrice ? Number((unitPrice * qty).toFixed(2)) : 0
    return {
      index: idx + 1,
      sku: String(item.sku).trim(),
      name: getDisplayProductName(item, lang),
      rawName: String(item.cleanNameEn || item.name || '').trim(),
      qty,
      hasPrice,
      unitPriceText: formatPrice(unitPrice, lang === 'en' ? 'Price TBD' : '价格待确认'),
      lineSubtotalText: hasPrice
        ? formatPrice(lineAmount, '')
        : lang === 'en'
          ? 'TBD'
          : '待核价',
    }
  })

  const quoteNo = `ATS-Q-${todayStr.replace(/-/g, '')}-${String(validItems.length).padStart(2, '0')}`
  const estimatedSubtotalText = knownAmount > 0
    ? formatPrice(knownAmount, '')
    : lang === 'en'
      ? 'To Be Confirmed'
      : '待人工核价'

  return {
    quoteNo,
    date: todayStr,
    customerCompany: String(quoteMeta.customerCompany || '').trim(),
    contactPerson: String(quoteMeta.contactPerson || '').trim(),
    destination: String(quoteMeta.destination || '').trim(),
    buyerNote: String(buyerNote || '').trim(),
    totalItems: validItems.length,
    totalQty,
    knownAmount: Number(knownAmount.toFixed(2)),
    estimatedSubtotalText,
    unpricedCount,
    rows,
    official: OFFICIAL_CONTACT,
  }
}

/**
 * 生成带 UTF-8 BOM 的 Excel 兼容报价清单 CSV
 */
export function buildQuoteCsvContent(options = {}) {
  const lang = options.lang === 'en' ? 'en' : 'zh'
  const quote = buildPrintableQuoteData(options)

  const metaRows = lang === 'zh'
    ? [
        ['单据名称', 'ATS 配件参考报价与询价清单 (Reference Quote Sheet)'],
        ['单据编号', quote.quoteNo],
        ['制表日期', quote.date],
        ['供方公司', `${OFFICIAL_CONTACT.companyCn} (${OFFICIAL_CONTACT.companyEn})`],
        ['官方联系', `Email: ${OFFICIAL_CONTACT.email} | WhatsApp: ${OFFICIAL_CONTACT.whatsappDisplay}`],
        ['客户/公司抬头', quote.customerCompany || '待补充'],
        ['收货国家/目的港', quote.destination || '待补充'],
        ['补充说明', quote.buyerNote || '无'],
        [],
        ['序号', '货号 (SKU)', '商品名称', '英文参考名', '采购数量', '参考单价 (USD)', '参考金额小计 (USD)'],
      ]
    : [
        ['Document', 'ATS Reference Quotation & RFQ Sheet'],
        ['Reference No.', quote.quoteNo],
        ['Date', quote.date],
        ['Supplier', OFFICIAL_CONTACT.companyEn],
        ['Official Contact', `Email: ${OFFICIAL_CONTACT.email} | WhatsApp: ${OFFICIAL_CONTACT.whatsappDisplay}`],
        ['Customer / Company', quote.customerCompany || 'TBD'],
        ['Destination / Terms', quote.destination || 'TBD'],
        ['Notes', quote.buyerNote || 'None'],
        [],
        ['No.', 'Part Number (SKU)', 'Product Name', 'English Reference', 'Qty', 'Unit Ref. Price (USD)', 'Line Subtotal (USD)'],
      ]

  const itemRows = quote.rows.map((row) => [
    row.index,
    row.sku,
    row.name,
    row.rawName,
    row.qty,
    row.unitPriceText,
    row.lineSubtotalText,
  ])

  const summaryRow = lang === 'zh'
    ? [
        '',
        '合计',
        `共 ${quote.totalItems} 款货号`,
        quote.unpricedCount > 0 ? `含 ${quote.unpricedCount} 款价格待确认` : '',
        quote.totalQty,
        '',
        quote.estimatedSubtotalText,
      ]
    : [
        '',
        'TOTAL',
        `${quote.totalItems} SKUs`,
        quote.unpricedCount > 0 ? `${quote.unpricedCount} SKU(s) Price TBD` : '',
        quote.totalQty,
        '',
        quote.estimatedSubtotalText,
      ]

  const footerNote = lang === 'zh'
    ? [['备注说明', '以上价格均为目录参考报价（不含运费与税费），车型与具体安装尺寸、实时库存及交期请以 ATS 官方邮件或 WhatsApp 最终人工确认为准。']]
    : [['Notice', 'All unit prices listed above are catalog reference prices (EXW/freight excluded). Exact fitment, final quotation, stock, and lead time are subject to confirmation by ATS team.']]

  const allRows = [...metaRows, ...itemRows, [], summaryRow, [], ...footerNote]
  return '\uFEFF' + allRows.map((line) => line.map(escapeCsvCell).join(',')).join('\r\n')
}

/**
 * 根据站长勾选/填写状态生成 WordPress 主站安全交付包（仅写入站长明确填写的项，未填项保留 [TO BE CONFIRMED]）
 */
export function buildWpPolicyDeliveryScript({
  draft = {},
  policyItems = [],
  ceItems = [],
  todayStr = new Date().toISOString().slice(0, 10),
} = {}) {
  const confirmedPolicies = []
  for (const item of policyItems) {
    const val = String(draft.policies?.[item.id] || '').trim()
    if (val) {
      confirmedPolicies.push({
        id: item.id,
        page: item.page,
        label: item.label,
        value: val,
      })
    }
  }

  const ceRemovals = []
  const ceVerified = []
  for (const ce of ceItems) {
    const entry = draft.ce?.[ce.id]
    if (entry?.status === 'no') {
      ceRemovals.push(ce)
    } else if (entry?.status === 'yes') {
      ceVerified.push({ ...ce, certNo: String(entry.certNo || '').trim() })
    }
  }

  const tawkPage = String(draft.accounts?.tawkPageId || '').trim()
  const tawkWidget = String(draft.accounts?.tawkWidgetId || '').trim()
  const paypalAccount = String(draft.accounts?.paypal || '').trim()

  const lines = [
    '<?php',
    '/**',
    ` * ATS 独立站 (atsglobalparts.com) · 阶段三上线拍板落地脚本`,
    ` * 生成日期：${todayStr}`,
    ' * 用法（仅在站长确认并备份数据库后，在 D:\\ats-site\\public_html 下运行）：',
    ' *   wp eval-file ats_apply_owner_launch_decisions.php',
    ' * 说明：',
    ' *   1. 严格遵守 AGENTS.md 红线：只处理站长明确拍板的项目，未填项保留原 [TO BE CONFIRMED] 不动。',
    ' *   2. 对已确认无证书的商品 ID，仅清理标题中的 CE Certified 字样，不修改商品价格、图片与分类。',
    ' */',
    "if (!defined('ABSPATH')) { exit('请通过 wp eval-file 运行此脚本\\n'); }",
    '',
    `$confirmedCount = ${confirmedPolicies.length};`,
    `$ceRemovalIds = [${ceRemovals.map((c) => c.postId).join(', ')}];`,
    'WP_CLI::log("开始检查站长已确认项目：政策条数={$confirmedCount}，需清理CE商品数=" . count($ceRemovalIds));',
    '',
    '// 一、清理站长确认无证书的 CE Certified 字样',
    'foreach ($ceRemovalIds as $postId) {',
    '  $post = get_post((int)$postId);',
    '  if (!$post) { WP_CLI::warning("未找到商品 ID: {$postId}"); continue; }',
    '  $cleanedTitle = preg_replace("/\\bCE\\s*(?:Certified|Approved)?\\b/i", "", $post->post_title);',
    '  $cleanedTitle = trim(preg_replace("/\\s{2,}/", " ", $cleanedTitle));',
    '  if ($cleanedTitle !== $post->post_title) {',
    '    wp_update_post(["ID" => $post->ID, "post_title" => $cleanedTitle]);',
    '    WP_CLI::success("已清理无证书 CE 字样：ID {$postId}");',
    '  }',
    '}',
    '',
    '// 二、已拍板 CE 证书留存记录：',
    ...(ceVerified.length > 0
      ? ceVerified.map((c) => `// - ID ${c.postId} (${c.nameCn}): 确认有证书，证书号 ${c.certNo || '待补录'}（保留描述）`)
      : ['// （暂无勾选保留证书的商品）']),
    '',
    '// 三、站长已拍板政策条款清单（供核对写入对应页面 ID 32809 / 32810 / 32811 / 3 / 4439）：',
    ...(confirmedPolicies.length > 0
      ? confirmedPolicies.map((p) => `// - [${p.page}] ${p.label}: ${p.value.replace(/\r?\n/g, ' ')}`)
      : ['// （当前尚未填写任何待拍板政策条款，保持原草稿 [TO BE CONFIRMED] 状态）']),
    '',
    '// 四、收款与在线客服配置参考：',
    `// - PayPal 企业主体状态：${paypalAccount || '[待站长注册]'}`,
    `// - tawk.to Page / Widget ID：${tawkPage || '[待提供]'} / ${tawkWidget || '[待提供]'}`,
    'WP_CLI::success("ATS 阶段三站长拍板执行完成。");',
  ]

  return {
    phpScript: lines.join('\n'),
    confirmedPolicyCount: confirmedPolicies.length,
    ceRemovalCount: ceRemovals.length,
    ceVerifiedCount: ceVerified.length,
  }
}
