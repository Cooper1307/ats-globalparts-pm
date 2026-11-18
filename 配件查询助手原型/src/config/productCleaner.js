/**
 * ATS 全店 464 条商品中英文标题、合规标签与规格参数清洗引擎
 * （纯内存规则映射，绝不篡改根目录只读 CSV 原文件）
 */

import { sanitizeComplianceText } from './siteConfig.js'

const TITLE_SPAM_PATTERNS = [
  { regex: /\b100%\s*(?:compatible|brand\s*new|genuine|original)\b/gi, flag: '去绝对化承诺' },
  { regex: /\b(?:guaranteed|zero\s*risk|fully\s*tested)\b/gi, flag: '去绝对化承诺' },
  { regex: /\b(?:1[- ]?year|6[- ]?month|12[- ]?month|24[- ]?month)\s*warranty\b/gi, flag: '去未拍板质保' },
  { regex: /\b1\s*Year\b(?=\s|$)/gi, flag: '去未拍板质保' },
  { regex: /\b(?:CE\s*Certified|CE\s*Approved|Price\s*with\s*CE|with\s*CE\s*ISO\s*Certification)\b/gi, flag: '去未核实CE' },
  { regex: /\bCE\b(?=\s+(?:muletto|Forklift|Factory|Movable|for\b|$))/gi, flag: '去未核实CE' },
  { regex: /\b(?:muletto|transpallet)\b/gi, flag: '去外语堆砌词' },
  { regex: /\b(?:Hot\s*Sale|Low\s*Cost|Cheap|Best\s*Price|Factory\s*Direct|Factory\s*Price|Factory\s*Supply|Top\s*Sellers?\s*202\d|High\s*End|Free\s*Shipping|Zero\s*Emission|Customizable|New\s*Top\s*Sellers?)\b/gi, flag: '去营销堆砌词' },
  { regex: /\bChina\s+(?=Mini\b|Forklift\b|Electric\b)/gi, flag: '去营销堆砌词' },
  { regex: /\bPrice\b(?=\s+(?:with|for|in|$))/gi, flag: '去营销堆砌词' },
  { regex: /\bEternalwin\b/gi, flag: '替换竞品词', replaceWith: 'ATS' },
]

// 合并冗长的连续吨位堆砌，例如 "1.5 Ton 2ton 2.5 Ton 3ton 5 Ton" -> "1.5–5T"
function compactTonnageChains(text = '') {
  let out = text
  // 匹配至少 3 个连续吨位写法
  out = out.replace(
    /\b(\d+(?:\.\d+)?)\s*(?:ton|tons|t)\s+(?:\d+(?:\.\d+)?\s*(?:ton|tons|t)\s+)+(\d+(?:\.\d+)?)\s*(?:ton|tons|t)\b/gi,
    (_, first, last) => `${first}–${last}T`,
  )
  // 匹配连续高度堆砌如 "3.5m 4m 5.5m"
  out = out.replace(
    /\b(\d+(?:\.\d+)?m)\s+(?:\d+(?:\.\d+)?m\s+)+(\d+(?:\.\d+)?m)\b/gi,
    (_, first, last) => `${first}–${last}`,
  )
  return out
}

// 词典规则：按匹配优先级从最具体部件/整机到通用品类生成准确中文品名
const ZH_TYPE_RULES = [
  // 电气与电池
  { test: /\bspherical plain.*bearing|joint bearing\b/i, zh: '向心关节轴承' },
  { test: /\bmast.*roller bearing|lifting roller bearing\b/i, zh: '门架滚轮轴承' },
  { test: /\bdeep groove ball bearing\b/i, zh: '深沟球轴承' },
  { test: /\bbattery charger|\bcharger\b/i, zh: '工业车辆充电机' },
  { test: /\blifepo4|lithium|li-on\b/i, zh: '磷酸铁锂动力电池' },
  { test: /\blead[- ]?acid|vrla|storage battery|motive battery|traction battery|6[- ]?evf/i, zh: '铅酸牵引蓄电池' },
  { test: /\bforklift battery|battery pack\b/i, zh: '叉车蓄电池组' },
  { test: /\beps steering motor|steering motor\b/i, zh: '电动转向电机总成' },
  { test: /\btraction motor|drive motor|walking motor|lifting motor\b/i, zh: '叉车行走/提升驱动电机' },
  { test: /\bmotor controller|speed controller|steering controller|hydraulic drive controller|module 48v/i, zh: '电控驱动控制器模块' },
  { test: /\bcontactor\b/i, zh: '直流液压接触器' },
  { test: /\belectromagnetic brake\b/i, zh: '电磁制动器总成' },
  { test: /\bwarning light|beacon|work light|headlight|tail light|spotlight\b/i, zh: '叉车LED警示工作灯' },

  // 手柄与操纵液压制动
  { test: /\bbrake master cylinder\b/i, zh: '叉车液压制动总泵' },
  { test: /\bbrake wheel cylinder\b/i, zh: '叉车液压制动分泵' },
  { test: /\bsteering hydraulic pump\b/i, zh: '转向液压油泵' },
  { test: /\bemergency stop|emergency key|belly push button\b/i, zh: '急停开关/防撞反向开关' },
  { test: /\bignition switch|lift switch\b/i, zh: '启动钥匙/升降控制开关' },
  { test: /\baccelerator|throttle\b/i, zh: '手柄加速器总成' },
  { test: /\bhandle (?:upper|bottom) cover\b/i, zh: '操纵手柄上/下护盖' },
  { test: /\bnylon rectangular handle\b/i, zh: '加厚尼龙矩形工业把手' },
  { test: /\bcontrol handle|steering handle arm|handle knob\b/i, zh: '搬运车操纵舵柄总成' },

  // 车身与转向车桥、货叉
  { test: /\bsteering knuckle king pin|king pin\b/i, zh: '叉车转向节主销' },
  { test: /\bsteering knuckle\b/i, zh: '叉车后桥转向节' },
  { test: /\brear.*steering hub|steering wheel hub|axle head wheel shell\b/i, zh: '转向轮毂及轴头壳体' },
  { test: /\btie rod|steering link|bellcrank|steering worm\b/i, zh: '转向横拉杆/蜗杆传动件' },
  { test: /\bclevis pin|flat head.*pin|locating pin|oem genuine pin\b/i, zh: 'GB882镀锌扁头定位销轴' },
  { test: /\bforklift forks?|fork teeth\b/i, zh: '叉车高强度锻打货叉' },
  { test: /\bpaper roll clamp\b/i, zh: '叉车纸卷旋转夹具属具' },
  { test: /\bbrake hub|brake shoes|disc brake pads\b/i, zh: '叉车制动毂与刹车蹄片' },
  { test: /\bdrive steering cover\b/i, zh: '驱动轮/转向轮防尘护罩' },

  // 轮系
  { test: /\bball transfer unit\b/i, zh: '输送线万向牛眼滚珠轮' },
  { test: /\bconveyor roller|idler roller|conveyor drum|pulley drum\b/i, zh: '工业链轮输送滚筒' },
  { test: /\bdrive wheel\b/i, zh: '电动搬运车驱动轮总成' },
  { test: /\bload wheel|pallet truck wheel\b/i, zh: '聚氨酯承重轮' },
  { test: /\bswivel.*caster|caster wheel|castor\b/i, zh: '工业万向重型脚轮' },
  { test: /\bomni wheel\b/i, zh: '重型全向橡胶麦克纳姆轮' },
  { test: /\btubeless.*tyre|vacuum tyre|pneumatic.*wheel|rubber wheel|replacement tire\b/i, zh: '工业实心/充气轮胎总成' },

  // 整机设备与工位器具
  { test: /\bcrawler.*crane|spider crane\b/i, zh: '全地形履带式液压蜘蛛吊车' },
  { test: /\bglass vacuum lifter|vacuum lifter\b/i, zh: '电动玻璃真空吸盘吊机' },
  { test: /\bscissor lift.*cart|scissor.*table|scissor.*platform|hydraulic scissor\b/i, zh: '移动式液压剪叉升降平台车' },
  { test: /\bdrum handler|drum rotator|drum trolley|drum.*dumper\b/i, zh: '工业油桶液压搬运翻转车' },
  { test: /\broll handler|coil lifter\b/i, zh: '液压卷材升降搬运车' },
  { test: /\bcantilever.*lifter\b/i, zh: '不锈钢悬臂式电动升降搬运车' },
  { test: /\bmobile lift truck|hydraulic lift truck\b/i, zh: '不锈钢移动式升降搬运车' },
  { test: /\bhand truck|2 wheel dolly|moving dolly|wooden dolly|platform trolley|platform cart|handcart\b/i, zh: '重型平板/双轮搬运手推车' },
  { test: /\bwheelbarrow\b/i, zh: '重载独轮手推工程斗车' },
  { test: /\bsnow pusher|snow plow\b/i, zh: '带轮钢制手推除雪铲车' },
  { test: /\bworktable|transport rack\b/i, zh: '带轮重型石材/板材移动工作台' },
  { test: /\btransmission jack\b/i, zh: '2吨卧式液压变速箱千斤顶' },
  { test: /\bhandheld.*printer|android handheld terminal\b/i, zh: '三防安卓手持仓储打印终端' },
  { test: /\bstorage shelf|storage shelves|tools rack|angle steel shelf|stainless steel shelving\b/i, zh: '重型不锈钢/仓储货架' },
  { test: /\bpallet stacker|electric stacker|semi electric.*stacker\b/i, zh: '电动托盘液压堆高车' },
  { test: /\breach forklift|reach truck\b/i, zh: '窄巷道前移式电动叉车' },
  { test: /\bmanual hydraulic pallet truck|hand pallet truck|weighing.*transporter|forklift scale\b/i, zh: '手动液压/称重托盘搬运车' },
  { test: /\belectric pallet truck|powered pallet\b/i, zh: '全电动托盘搬运车' },
  { test: /\b3 wheel.*forklift|3-wheel electric forklift\b/i, zh: '三支点座驾式电动叉车' },
  { test: /\belectric forklift|battery forklift\b/i, zh: '蓄电池平衡重式电动叉车' },
  { test: /\bforklift\b/i, zh: '工业平衡重叉车' },
]

function extractSpecTags(name = '', capacity = '', sku = '') {
  const tags = []
  const source = `${name} ${capacity}`

  // 提取电压/容量如 24V 30Ah / 12V 100Ah
  const voltAh = source.match(/\b(\d+(?:\.\d+)?)\s*V\s*(\d+(?:\.\d+)?)\s*Ah\b/i)
  if (voltAh) {
    tags.push(`${voltAh[1]}V/${voltAh[2]}Ah`)
  } else {
    const voltOnly = source.match(/\b(12|24|36|48|72|80)\s*V\b/i)
    if (voltOnly) tags.push(`${voltOnly[1]}V`)
  }

  // 提取载重/吨位如 1.5T / 2000kg / 200kg
  if (capacity) {
    tags.push(capacity.replace(/吨/g, 'T').replace(/\s+/g, ''))
  } else {
    const tonRange = source.match(/\b(\d+(?:\.\d+)?)\s*[–-]\s*(\d+(?:\.\d+)?)\s*T\b/i)
    const tonSingle = source.match(/\b(\d+(?:\.\d+)?)\s*(?:ton|tons)\b/i)
    const kgMatch = source.match(/\b(\d{3,4})\s*kg\b/i)
    if (tonRange) tags.push(`${tonRange[1]}–${tonRange[2]}吨`)
    else if (tonSingle) tags.push(`${tonSingle[1]}吨`)
    else if (kgMatch) tags.push(`${kgMatch[1]}kg`)
  }

  // 提取不锈钢材质
  if (/\b304\s*316|316\s*stainless/i.test(source)) tags.push('304/316不锈钢')
  else if (/\b304\s*stainless/i.test(source)) tags.push('304不锈钢')
  else if (/\bstainless steel\b/i.test(source)) tags.push('不锈钢')
  else if (/\bpolyurethane|\bpu\b/i.test(source)) tags.push('聚氨酯PU')

  // 提取尺寸如 60*90*44*36mm / 10x3.50-4 / 80x70
  const dimMatch = source.match(/\b\d+(?:\.\d+)?[*x×]\d+(?:\.\d+)?(?:[*x×]\d+(?:\.\d+)?)?(?:[*x×]\d+(?:\.\d+)?)?\s*mm\b/i)
  if (dimMatch) tags.push(dimMatch[0].replace(/\s+/g, ''))

  // 提炼可辨识件号前缀（若 SKU 本身含字母或非纯13位采集数字ID）
  if (sku && !/^\d{10,}$/.test(sku) && !tags.some((t) => t.includes(sku))) {
    return { prefixCode: sku, specTags: [...new Set(tags)].slice(0, 3) }
  }
  const embeddedCode = name.match(/\b([A-Z]{1,4}\d{2,4}[-/]?[A-Z0-9-]*|\d{3,5}[A-Z]\d?-\d{4,6})\b/)
  return {
    prefixCode: embeddedCode ? embeddedCode[1] : '',
    specTags: [...new Set(tags)].slice(0, 3),
  }
}

/**
 * 清洗单件商品的中英文名称，返回清洗前后状态与合规标记
 */
export function cleanProductTitle(row = {}, gov = null) {
  const rawName = String(row['Name'] || '').trim()
  const sku = String(row['SKU'] || '').trim()
  const capacity = String(row['Attribute 2 value(s)'] || '').trim()

  const flags = new Set()
  let cleanEn = sanitizeComplianceText(rawName)
  if (cleanEn !== rawName) flags.add('去绝对化承诺')

  const hasUnverifiedCe = /\bCE(?:\s*(?:Certified|Approved))?\b/i.test(rawName)

  for (const rule of TITLE_SPAM_PATTERNS) {
    if (rule.regex.test(cleanEn)) {
      flags.add(rule.flag)
      cleanEn = cleanEn.replace(rule.regex, rule.replaceWith || '')
    }
  }

  const compacted = compactTonnageChains(cleanEn)
  if (compacted !== cleanEn) {
    flags.add('精简多吨位堆砌')
    cleanEn = compacted
  }

  // 规范大小写细节与多余空白/末尾无意义介词
  cleanEn = cleanEn
    .replace(/\bfor\s*$/i, '')
    .replace(/\bwith\s*$/i, '')
    .replace(/\s{2,}/g, ' ')
    .replace(/\s+([,.;])/g, '$1')
    .replace(/^[,\-–\s]+|[,\-–\s]+$/g, '')
    .trim()

  // 截断超长 SEO 尾部（如超过 96 字符且带 "for Warehouse / for Industrial..." 冗余尾）
  if (cleanEn.length > 96) {
    const trimmedTail = cleanEn.replace(/\s+for\s+(?:Food|Factory|Warehouse|Industrial|Commercial|Logistics|Construction|Pharmaceutical|Workshop|Packaging|Home|Restaurant|Beach).*$/i, '')
    if (trimmedTail.length >= 28 && trimmedTail.length < cleanEn.length) {
      cleanEn = trimmedTail.trim()
      flags.add('精简冗长场景后缀')
    }
  }

  // 生成标准中文品名
  let baseZh = ''
  for (const rule of ZH_TYPE_RULES) {
    if (rule.test.test(rawName) || rule.test.test(sku)) {
      baseZh = rule.zh
      break
    }
  }
  if (!baseZh) {
    const subCn = gov?.subCategory ? String(gov.subCategory).replace(/\s*\(.+\)$/, '').trim() : ''
    baseZh = subCn || gov?.group || '工业车辆及仓储配件'
  }

  const { prefixCode, specTags } = extractSpecTags(cleanEn, capacity, sku)
  const zhParts = [baseZh]
  if (specTags.length > 0) {
    zhParts.push(`（${specTags.join(' · ')}）`)
  }
  const cleanNameZh = prefixCode && !baseZh.includes(prefixCode)
    ? `${prefixCode} ${zhParts.join('')}`
    : zhParts.join('')

  return {
    cleanNameEn: cleanEn || rawName || sku,
    cleanNameZh,
    titleCleanupFlags: [...flags],
    wasTitleCleaned: flags.size > 0 || cleanEn !== rawName,
    hasUnverifiedCe,
  }
}

/**
 * 汇总 464 条商品的标题与参数清洗统计（供治理面板展示）
 */
export function buildCleaningSummary(products = []) {
  let cleanedTitleCount = 0
  let ceFlaggedCount = 0
  let warrantyStrippedCount = 0
  let spamStrippedCount = 0
  let brandSanitizedCount = 0
  const samples = []

  for (const p of products) {
    const flags = p.titleCleanupFlags || []
    if (p.wasTitleCleaned) cleanedTitleCount++
    if (p.hasUnverifiedCe) ceFlaggedCount++
    if (flags.includes('去未拍板质保')) warrantyStrippedCount++
    if (flags.includes('去营销堆砌词') || flags.includes('去外语堆砌词') || flags.includes('精简多吨位堆砌') || flags.includes('精简冗长场景后缀')) {
      spamStrippedCount++
    }
    if (flags.includes('替换竞品词')) brandSanitizedCount++

    if (p.wasTitleCleaned && samples.length < 10) {
      samples.push({
        sku: p.sku,
        rawName: p.name,
        cleanNameEn: p.cleanNameEn,
        cleanNameZh: p.cleanNameZh,
        flags,
        hasUnverifiedCe: Boolean(p.hasUnverifiedCe),
      })
    }
  }

  return {
    total: products.length,
    cleanedTitleCount,
    ceFlaggedCount,
    warrantyStrippedCount,
    spamStrippedCount,
    brandSanitizedCount,
    samples,
  }
}
