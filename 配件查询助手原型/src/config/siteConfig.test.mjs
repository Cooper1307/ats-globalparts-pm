import test from 'node:test'
import assert from 'node:assert/strict'
import {
  OFFICIAL_CONTACT,
  formatPrice,
  detectQuestionLang,
  sanitizeComplianceText,
  buildInquiryLinks,
  ensureClosingLine,
  rankCandidateProducts,
  buildCsvGroundedAnswer,
  buildBatchInquiryLinks,
  normalizeSearchCode,
  matchesProductQuery,
  findCrossLinkedProducts,
  buildFindMoreFallback,
  buildProductJsonLd,
  translateCategory,
  translateSubCategory,
  translateVehicle,
  translateCapacity,
  formatPriceByLang,
  parseCleanSpecs,
} from './siteConfig.js'
import { governProductCategory } from './categoryGovernance.js'

test('formatPrice removes decorative .00 trailing zeros and keeps real decimals', () => {
  assert.equal(formatPrice(420), '$420')
  assert.equal(formatPrice(15625), '$15625')
  assert.equal(formatPrice(98.58), '$98.58')
  assert.equal(formatPrice(1.77), '$1.77')
  assert.equal(formatPrice(98.5), '$98.5')
  assert.equal(formatPrice(0), '价格待确认')
  assert.equal(formatPrice(null), '价格待确认')
  assert.equal(formatPrice(''), '价格待确认')
})

test('sanitizeComplianceText strips prohibited absolute expressions and .00 prices', () => {
  const dirty = 'This part is 100% compatible and guaranteed with zero risk, fully tested at $420.00 or $98.58.'
  const clean = sanitizeComplianceText(dirty)
  assert.equal(/100%\s*compatible/i.test(clean), false)
  assert.equal(/\bguaranteed\b/i.test(clean), false)
  assert.equal(/\bzero\s*risk\b/i.test(clean), false)
  assert.equal(/\bfully\s*tested\b/i.test(clean), false)
  assert.equal(clean.includes('$420'), true)
  assert.equal(clean.includes('$420.00'), false)
  assert.equal(clean.includes('$98.58'), true)
})

test('buildInquiryLinks includes official email, official WhatsApp, and SKU', () => {
  const inquiry = buildInquiryLinks({
    skus: ['AC15', 'M25'],
    productName: 'PU Load Wheel',
    question: '适合叉车吗？',
    lang: 'zh',
  })
  assert.equal(inquiry.email, 'maxtan@atstrading.cn')
  assert.equal(inquiry.whatsapp, '+86 152 8265 1307')
  assert.equal(inquiry.whatsappUrl.startsWith('https://wa.me/8615282651307?text='), true)
  assert.equal(inquiry.mailtoUrl.startsWith('mailto:maxtan@atstrading.cn?subject='), true)
  assert.equal(decodeURIComponent(inquiry.whatsappUrl).includes('AC15'), true)
  assert.equal(decodeURIComponent(inquiry.mailtoUrl).includes('AC15'), true)
})

test('detectQuestionLang identifies Chinese and English queries', () => {
  assert.equal(detectQuestionLang('适合叉车的承重轮有哪些？'), 'zh')
  assert.equal(detectQuestionLang('Which PU load wheel fits an electric pallet truck?'), 'en')
})

test('ensureClosingLine appends official contact and 建议询价 in matching language', () => {
  const zhOut = ensureClosingLine('推荐货号 M25，价格 $420.00。', 'zh', ['M25'])
  assert.equal(zhOut.includes('建议询价'), true)
  assert.equal(zhOut.includes(OFFICIAL_CONTACT.email), true)
  assert.equal(zhOut.includes(OFFICIAL_CONTACT.whatsappDisplay), true)
  assert.equal(zhOut.includes('$420.00'), false)

  const enOut = ensureClosingLine('Recommended SKU: M25.', 'en', ['M25'])
  assert.equal(enOut.includes('Inquiry Recommended'), true)
  assert.equal(enOut.includes(OFFICIAL_CONTACT.email), true)
  assert.equal(enOut.includes(OFFICIAL_CONTACT.whatsappDisplay), true)
})

test('rankCandidateProducts prioritizes exact SKU and relevant keywords', () => {
  const mockProducts = [
    {
      id: 1,
      sku: 'AC15',
      name: '1.5T Electric Forklift',
      originalTitle: '1.5吨电动叉车',
      group: '整机设备',
      categories: '整机设备',
      capacity: '1.5 T',
      vehicles: ['叉车'],
      searchText: 'ac15 1.5t electric forklift 1.5吨电动叉车 整机设备',
    },
    {
      id: 2,
      sku: 'W-PU-8070',
      name: 'Polyurethane Load Wheel 80x70 for Electric Pallet Truck',
      originalTitle: '电动托盘车聚氨酯承重轮 80x70',
      group: '轮系',
      categories: '轮系 > 承重轮',
      capacity: '2 T',
      vehicles: ['电动托盘车'],
      searchText: 'w-pu-8070 polyurethane load wheel 80x70 electric pallet truck 电动托盘车聚氨酯承重轮 轮系',
    },
  ]

  const byWheel = rankCandidateProducts(mockProducts, { question: '适合电动托盘车的聚氨酯承重轮是哪个' })
  assert.equal(byWheel[0].sku, 'W-PU-8070')

  const byExactSku = rankCandidateProducts(mockProducts, { sku: 'AC15', question: '这个件的参数是什么' })
  assert.equal(byExactSku[0].sku, 'AC15')

  const zhGrounded = buildCsvGroundedAnswer(byWheel, {
    question: '适合电动托盘车的聚氨酯承重轮是哪个',
    lang: 'zh',
    totalCount: 464,
  })
  assert.equal(zhGrounded.includes('W-PU-8070'), true)
  assert.equal(zhGrounded.includes('参考匹配'), true)
  assert.equal(zhGrounded.includes('建议询价'), true)
  assert.equal(zhGrounded.includes(OFFICIAL_CONTACT.email), true)
  assert.equal(zhGrounded.includes(OFFICIAL_CONTACT.whatsappDisplay), true)
})

test('buildBatchInquiryLinks formats multiple SKUs and quantities without .00 trailing zeros', () => {
  const batch = buildBatchInquiryLinks({
    items: [
      { sku: 'AC15', name: '1.5T Electric Forklift', price: 15625, qty: 2 },
      { sku: '60*80', name: 'ATS Polyurethane Load Wheel', price: 50.86, qty: 10 },
    ],
    buyerNote: '发往鹿特丹港，请报 CIF 价',
    lang: 'zh',
  })
  assert.equal(batch.totalItems, 2)
  assert.equal(batch.totalQty, 12)
  assert.equal(batch.summaryText.includes('AC15'), true)
  assert.equal(batch.summaryText.includes('60*80'), true)
  assert.equal(batch.summaryText.includes('$15625'), true)
  assert.equal(batch.summaryText.includes('$15625.00'), false)
  assert.equal(batch.summaryText.includes('$50.86'), true)
  assert.equal(batch.whatsappUrl.startsWith('https://wa.me/8615282651307?text='), true)
  assert.equal(batch.mailtoUrl.startsWith('mailto:maxtan@atstrading.cn?subject='), true)
})

test('governProductCategory fixes misclassified machines in 轮系, batteries in 车身/密封件包, and empty categories', () => {
  // 1. User screenshot item #1: Wheeled Drum Handler wrongly in 轮系 -> must be 整机设备
  const drumHandler = governProductCategory({
    SKU: '12000002230366',
    Name: 'Heavy-Duty Stainless Steel Hydraulic Wheeled Drum Handler Mobile Drum Rotator Tilter for Industrial Factory',
    Categories: '轮系',
    'Regular price': '1146.6',
  })
  assert.equal(drumHandler.group, '整机设备')
  assert.equal(drumHandler.isGoverned, true)

  // 2. User screenshot item #2: Scissor Lift Platform Cart wrongly in 轮系 -> must be 整机设备
  const scissorCart = governProductCategory({
    SKU: '12000002238296',
    Name: '304 Stainless Steel Scissor Lift Platform Cart Wheeled Mobility for Pharmaceutical Food Industries',
    Categories: '轮系',
    'Regular price': '1258.6',
  })
  assert.equal(scissorCart.group, '整机设备')
  assert.equal(scissorCart.isGoverned, true)

  // 3. User screenshot item #4: Hand Truck 2 Wheel Dolly wrongly in 轮系 -> must be 整机设备
  const handTruck = governProductCategory({
    SKU: 'kt 620',
    Name: 'Heavy Duty 200kg Stainless Steel Hand Truck 2 Wheel Dolly for Food Service Hospital and Laboratory Use',
    Categories: '轮系',
    'Regular price': '497.6',
  })
  assert.equal(handTruck.group, '整机设备')
  assert.equal(handTruck.isGoverned, true)

  // 4. Plastic Body Battery wrongly in 车身 -> must be 电气与电池
  const battery = governProductCategory({
    SKU: '1601828494551',
    Name: '12V 65Ah SL/CL Series Lead-Acid Battery Maintenance-Free New Plastic Body Hot Sale',
    Categories: '车身',
    'Regular price': '138',
  })
  assert.equal(battery.group, '电气与电池')
  assert.equal(battery.isGoverned, true)

  // 5. Sealed Battery wrongly in 手柄 > 密封件包 -> must be 电气与电池
  const sealedBattery = governProductCategory({
    SKU: '6-EVF-59T-B',
    Name: 'Chaowei CWEP12-70 6-EVF-59T Industrial 12V 70Ah VRLA Lead Acid Traction Battery Sealed',
    Categories: '手柄 > 密封件包',
    'Regular price': '119.6',
  })
  assert.equal(sealedBattery.group, '电气与电池')
  assert.equal(sealedBattery.isGoverned, true)

  // 6. Steering Knuckle wrongly in 轮系 -> must be 车身
  const knuckle = governProductCategory({
    SKU: 'CPCD30',
    Name: 'RH LH Steering Knuckle Forklift Parts for Heli CPCD30 Forklift Rear Axle Steering Axle Head Knuckle',
    Categories: '轮系',
    'Regular price': '100.56',
  })
  assert.equal(knuckle.group, '车身')
  assert.equal(knuckle.isGoverned, true)

  // 7. Unclassified Conveyor Roller -> must be 轮系
  const roller = governProductCategory({
    SKU: '1601722826496',
    Name: 'ATS 304 316 Stainless Steel Sprocket Conveyor Roller Customizable Chain Driven Drum',
    Categories: '',
    'Regular price': '30',
  })
  assert.equal(roller.group, '轮系')
  assert.equal(roller.isGoverned, true)
})

test('matchesProductQuery supports hyphen/space-tolerant SKU and part number search', () => {
  const driveWheel = {
    sku: '1601846520989',
    name: 'TZ09-D075 Horizontal Drive Wheel Assembly for Electric Pallet Truck',
    originalTitle: 'TZ09-D075 卧式驱动轮总成',
    group: '轮系',
    subCategory: '驱动轮 (Drive Wheels)',
  }
  const dolly = {
    sku: 'kt 620',
    name: 'Heavy Duty 200kg Stainless Steel Hand Truck 2 Wheel Dolly',
    originalTitle: '不锈钢双轮手推车',
    group: '整机设备',
    subCategory: '油桶搬运车、平板手推车与工位器具',
  }
  assert.equal(normalizeSearchCode('TZ09-D075'), 'tz09d075')
  assert.equal(matchesProductQuery(driveWheel, 'TZ09D075'), true)
  assert.equal(matchesProductQuery(driveWheel, 'TZ09-D075'), true)
  assert.equal(matchesProductQuery(dolly, 'kt620'), true)
  assert.equal(matchesProductQuery(dolly, 'kt 620'), true)
})

test('findCrossLinkedProducts links spare parts to complete machines and vice versa', () => {
  const catalog = [
    { id: 1, sku: 'AC15', name: '1.5T Electric Forklift', group: '整机设备', vehicles: ['叉车'], capacity: '1.5 T', price: 15625 },
    { id: 2, sku: 'PT20', name: '2T Electric Pallet Truck', group: '整机设备', vehicles: ['电动托盘车'], capacity: '2 T', price: 3200 },
    { id: 3, sku: 'PU-8070', name: 'PU Load Wheel for Pallet Truck', group: '轮系', vehicles: ['电动托盘车'], capacity: '2 T', price: 45 },
    { id: 4, sku: 'BAT-24V', name: '24V Lithium Battery for Pallet Truck', group: '电气与电池', vehicles: ['电动托盘车'], capacity: '2 T', price: 680 },
  ]

  // Part -> Machines
  const fromPart = findCrossLinkedProducts(catalog, catalog[2], 2)
  assert.equal(fromPart.mode, 'part-to-machines')
  assert.equal(fromPart.items[0].sku, 'PT20')

  // Machine -> Parts
  const fromMachine = findCrossLinkedProducts(catalog, catalog[1], 2)
  assert.equal(fromMachine.mode, 'machine-to-parts')
  assert.equal(fromMachine.items.every((p) => p.group !== '整机设备'), true)
})

test('buildFindMoreFallback and buildProductJsonLd produce compliant outputs', () => {
  const catalog = [
    { id: 1, sku: 'PU-8070', name: 'PU Load Wheel 80x70', group: '轮系', categories: '轮系 > 承重轮与工业脚轮', vehicles: ['电动托盘车'], price: 420, inStock: true },
  ]
  const fallback = buildFindMoreFallback(catalog, { query: 'LINDE-OEM-8070', lang: 'zh' })
  assert.equal(fallback.query, 'LINDE-OEM-8070')
  assert.equal(fallback.suggestions.length > 0, true)
  assert.equal(fallback.customInquiry.email, 'maxtan@atstrading.cn')

  const jsonLd = buildProductJsonLd(catalog[0])
  assert.equal(jsonLd['@type'], 'Product')
  assert.equal(jsonLd.sku, 'PU-8070')
  assert.equal(jsonLd.offers.price, '420')
})

test('translateCategory, translateSubCategory, translateVehicle, and formatPriceByLang localize Chinese terms to English', () => {
  assert.equal(translateCategory('整机设备', 'en'), 'Complete Machines')
  assert.equal(translateCategory('电气与电池', 'en'), 'Electrical & Batteries')
  assert.equal(translateCategory('手柄 > 密封件包', 'en'), 'Controls & Switches > Seal Kits')
  assert.equal(translateSubCategory('门架滚轮轴承与关节轴承 (Mast & Spherical Bearings)', 'en'), 'Mast & Spherical Bearings')
  assert.equal(translateSubCategory('门架滚轮轴承与关节轴承 (Mast & Spherical Bearings)', 'zh'), '门架滚轮轴承与关节轴承')
  assert.equal(translateSubCategory('叉车、堆高车与托盘搬运车', 'en'), 'Forklifts, Stackers & Pallet Trucks')
  assert.equal(translateVehicle('电动托盘车', 'en'), 'Electric Pallet Trucks')
  assert.equal(translateCapacity('1.5 吨', 'en'), '1.5 T')
  assert.equal(formatPriceByLang(0, 'en'), 'Price on Request')
  assert.equal(formatPriceByLang(0, 'zh'), '价格待确认')
})

test('parseCleanSpecs filters None rows, extracts volume pricing, and localizes labels', () => {
  const rawDesc = [
    'Condition: None',
    'Fork Specifications( L*W*H): None',
    'Place of Origin: China',
    'Operating Mode: Ride-on',
    'Volume pricing — ≥1 pcs: 12500.00; ≥5 pcs: 7500.00',
    'Model Number: AC15',
  ].join('\n')

  const parsedZh = parseCleanSpecs(rawDesc, 'zh')
  assert.equal(parsedZh.specs.length, 3)
  assert.deepEqual(parsedZh.specs[0], { label: '产地', value: '中国 (China)' })
  assert.deepEqual(parsedZh.specs[1], { label: '操作方式', value: '座驾式 (Ride-on)' })
  assert.deepEqual(parsedZh.specs[2], { label: '型号 / 件号', value: 'AC15' })
  assert.equal(parsedZh.volumePricing, '≥1 pcs: 12500; ≥5 pcs: 7500')

  const parsedEn = parseCleanSpecs(rawDesc, 'en')
  assert.deepEqual(parsedEn.specs[0], { label: 'Place of Origin', value: 'China' })
})

test('cleanProductTitle strips spam/unverified CE/warranty and generates clean bilingual titles', async () => {
  const { cleanProductTitle, buildCleaningSummary } = await import('./productCleaner.js')

  const forklift = cleanProductTitle(
    {
      SKU: 'AC15',
      Name: 'ATS Low Cost All Way Battery Forklift Truck 1.5 Ton 2ton 2.5 Ton 3ton 5 Ton China Mini Electric Forklift Price with CE muletto',
      'Attribute 2 value(s)': '',
    },
    { group: '整机设备', subCategory: '叉车、堆高车与托盘搬运车' },
  )
  assert.equal(/muletto|low cost|price with ce/i.test(forklift.cleanNameEn), false)
  assert.equal(forklift.cleanNameEn.includes('1.5–5T'), true)
  assert.equal(forklift.cleanNameZh.includes('AC15'), true)
  assert.equal(forklift.cleanNameZh.includes('蓄电池平衡重式电动叉车'), true)
  assert.equal(forklift.hasUnverifiedCe, true)
  assert.equal(forklift.wasTitleCleaned, true)

  const glassLifter = cleanProductTitle(
    {
      SKU: '1601948802794',
      Name: 'Eternalwin CE Certified 400kg Capacity 4 Suckers Electric Glass Vacuum Lifter 5m Max Lifting Height 8in Pad Diameter 1 Year',
      'Attribute 2 value(s)': '400kg',
    },
    { group: '整机设备', subCategory: '剪叉升降平台、起重与高空设备' },
  )
  assert.equal(/eternalwin|ce certified|1 year/i.test(glassLifter.cleanNameEn), false)
  assert.equal(glassLifter.cleanNameEn.startsWith('ATS '), true)
  assert.equal(glassLifter.cleanNameZh.includes('电动玻璃真空吸盘吊机'), true)
  assert.equal(glassLifter.titleCleanupFlags.includes('替换竞品词'), true)

  const summary = buildCleaningSummary([
    { sku: 'AC15', name: 'raw', ...forklift },
    { sku: '1601948802794', name: 'raw', ...glassLifter },
  ])
  assert.equal(summary.cleanedTitleCount, 2)
  assert.equal(summary.ceFlaggedCount, 2)
  assert.equal(summary.brandSanitizedCount, 1)
})

test('buildQuoteCsvContent and buildPrintableQuoteData format valid quotes without .00 or fabricated prices', async () => {
  const { buildQuoteCsvContent, buildPrintableQuoteData } = await import('./quoteExport.js')

  const quote = buildPrintableQuoteData({
    items: [
      { sku: 'AC15', cleanNameZh: 'AC15 电动叉车', cleanNameEn: 'AC15 Electric Forklift', price: 15625, qty: 2 },
      { sku: '1601741465007', cleanNameZh: '待核价配件', cleanNameEn: 'Pending Part', price: 0, qty: 1 },
    ],
    quoteMeta: { customerCompany: 'Nordic Logistics GmbH', destination: 'Hamburg, CIF' },
    buyerNote: '请核实交付周期',
    lang: 'zh',
    todayStr: '2026-11-17',
  })

  assert.equal(quote.quoteNo, 'ATS-Q-20261117-02')
  assert.equal(quote.totalQty, 3)
  assert.equal(quote.unpricedCount, 1)
  assert.equal(quote.estimatedSubtotalText, '$31250')
  assert.equal(quote.rows[1].unitPriceText, '价格待确认')

  const csv = buildQuoteCsvContent({
    items: [
      { sku: 'AC15', cleanNameZh: 'AC15 电动叉车', cleanNameEn: 'AC15 Electric Forklift', price: 15625, qty: 2 },
    ],
    quoteMeta: { customerCompany: 'Nordic Logistics GmbH', destination: 'Hamburg, CIF' },
    lang: 'en',
    todayStr: '2026-11-17',
  })
  assert.equal(csv.startsWith('\uFEFF'), true)
  assert.equal(csv.includes('Nordic Logistics GmbH'), true)
  assert.equal(csv.includes('$15625'), true)
  assert.equal(csv.includes('$15625.00'), false)
  assert.equal(csv.includes('maxtan@atstrading.cn'), true)
})

test('buildWpPolicyDeliveryScript outputs only confirmed policies and CE removals', async () => {
  const { buildWpPolicyDeliveryScript } = await import('./quoteExport.js')

  const res = buildWpPolicyDeliveryScript({
    draft: {
      policies: { quote_validity: '14 calendar days' },
      ce: { 29361: { status: 'no', certNo: '' }, 32203: { status: 'yes', certNo: 'CE-ATS-001' } },
      accounts: { paypal: '', tawkPageId: 'page123', tawkWidgetId: 'default' },
    },
    policyItems: [
      { id: 'quote_validity', page: 'Terms (32809)', label: '报价有效期' },
      { id: 'moq_rule', page: 'Terms (32809)', label: '起订量' },
    ],
    ceItems: [
      { id: '29361', postId: '29361', nameCn: '前移式叉车' },
      { id: '32203', postId: '32203', nameCn: '蜘蛛吊' },
    ],
    todayStr: '2026-11-17',
  })
  assert.equal(res.confirmedPolicyCount, 1)
  assert.equal(res.ceRemovalCount, 1)
  assert.equal(res.ceVerifiedCount, 1)
  assert.equal(res.phpScript.includes('$ceRemovalIds = [29361];'), true)
  assert.equal(res.phpScript.includes('CE-ATS-001'), true)
  assert.equal(res.phpScript.includes('起订量'), false)
})

