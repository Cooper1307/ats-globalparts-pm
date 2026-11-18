import { useEffect, useMemo, useState } from 'react'
import { buildWpPolicyDeliveryScript } from '../config/quoteExport.js'

const STORAGE_KEY = 'ats_owner_decisions_draft_v1'

const POLICY_ITEMS = [
  {
    id: 'quote_validity',
    page: 'Terms & Conditions (ID 32809)',
    label: '1. 报价单有效期（几天）',
    labelEn: '1. Quotation Validity Period (Days)',
    hint: '太短客户来不及内部审批，太长原材料/汇率波动风险高',
    hintEn: 'Recommended 7–15 calendar days to balance customer approval and raw material fluctuation',
    placeholder: '待站长填写（如：7 calendar days / 15 calendar days）',
    placeholderEn: 'Owner input (e.g. 7 calendar days / 15 calendar days)',
    suggestions: ['7 calendar days', '14 calendar days', '30 calendar days'],
  },
  {
    id: 'moq_rule',
    page: 'Terms & Conditions (ID 32809)',
    label: '2. 最低起订量（MOQ）',
    labelEn: '2. Minimum Order Quantity (MOQ)',
    hint: '配件与整机可分开写',
    hintEn: 'Can be specified separately for complete machines and spare parts',
    placeholder: '待站长填写（如：整机 1 台，标准配件 1 件起，定制件按批次确认）',
    placeholderEn: 'Owner input (e.g. 1 unit for machines; 1 pc for standard spare parts)',
    suggestions: ['1 unit for complete machines; 1 pc for standard spare parts'],
  },
  {
    id: 'payment_methods',
    page: 'Terms & Conditions (ID 32809)',
    label: '3. 接受的付款方式',
    labelEn: '3. Accepted Payment Methods',
    hint: '需与收款路线「小额样品 PayPal + 大货对公 T/T 电汇」对齐',
    hintEn: 'Align with corporate PayPal for samples + T/T wire transfer for bulk orders',
    placeholder: '待站长填写（如：PayPal for sample orders, T/T bank transfer for bulk orders）',
    placeholderEn: 'Owner input (e.g. PayPal for sample orders, T/T bank transfer for bulk orders)',
    suggestions: ['PayPal for small/sample orders; T/T wire transfer (30% deposit, 70% before shipment) for bulk orders'],
  },
  {
    id: 'custom_cancel',
    page: 'Terms & Conditions (ID 32809)',
    label: '4. 定制品取消与定金规则',
    labelEn: '4. Custom Order Cancellation & Deposit Policy',
    hint: '定制规格投产后取消，已发生材料与工时费谁承担',
    hintEn: 'Specify cancellation terms before and after production begins',
    placeholder: '待站长填写（如：排产前可退，排产后定金不退）',
    placeholderEn: 'Owner input (e.g. Non-refundable deposit once custom production starts)',
    suggestions: ['Custom orders cannot be cancelled once production starts; deposit is non-refundable after production begins'],
  },
  {
    id: 'liability_cap',
    page: 'Terms & Conditions (ID 32809)',
    label: '5. 赔偿责任上限',
    labelEn: '5. Limitation of Liability Cap',
    hint: '外贸常规写法为“不超过该争议商品的实际货款金额”',
    hintEn: 'Standard B2B clause: capped at the purchase price of the disputed item',
    placeholder: '待站长填写（如：不超过对应订单商品的货款总额）',
    placeholderEn: 'Owner input (e.g. Capped at the invoice value of the specific item)',
    suggestions: ['Maximum liability shall not exceed the actual purchase price paid for the specific item in question'],
  },
  {
    id: 'governing_law',
    page: 'Terms & Conditions (ID 32809)',
    label: '6. 适用法律与争议管辖地',
    labelEn: '6. Governing Law & Jurisdiction',
    hint: '公司主体在武汉（ATS INTERNATIONAL TRADING）',
    hintEn: 'Registered entity in Wuhan, Hubei, P.R.China',
    placeholder: '待站长填写（如：Laws of the PRC, jurisdiction in Wuhan, Hubei）',
    placeholderEn: 'Owner input (e.g. Laws of the PRC, jurisdiction in Wuhan, Hubei)',
    suggestions: ['Laws of the People’s Republic of China, with competent courts in Wuhan, Hubei Province'],
  },
  {
    id: 'lead_time',
    page: 'Shipping & Delivery (ID 32810)',
    label: '7. 备货与发货时效（现货 vs 整机/定制）',
    labelEn: '7. Handling & Dispatch Lead Time (In-Stock vs. Machines)',
    hint: '建议留足余量，避免海关或排产延误造成违约',
    hintEn: 'Allow buffer for export customs and factory scheduling',
    placeholder: '待站长填写（如：现货配件 3-7 个工作日，整机/定制 15-30 个工作日）',
    placeholderEn: 'Owner input (e.g. 3–7 business days for parts; 15–30 business days for machines)',
    suggestions: ['3–7 business days for in-stock parts; 15–30 business days for complete machines or customized items'],
  },
  {
    id: 'incoterms_duty',
    page: 'Shipping & Delivery (ID 32810)',
    label: '8. 默认贸易术语、运费与目的国关税承担',
    labelEn: '8. Default Incoterms, Freight & Import Duties',
    hint: '常见为 EXW / FOB 报价，目的国清关与进口税费由买方承担',
    hintEn: 'Standard EXW/FOB pricing; buyer handles destination customs and duties',
    placeholder: '待站长填写（如：默认 EXW/FOB，运费按实核算，目的国关税由买方自理）',
    placeholderEn: 'Owner input (e.g. Default EXW/FOB; import duties borne by buyer)',
    suggestions: ['Prices are EXW/FOB by default; international freight is quoted per order, and import duties/taxes are borne by the buyer'],
  },
  {
    id: 'return_window',
    page: 'Returns & Warranty (ID 32811)',
    label: '9. 收货后可申请退换货期限（几天）',
    labelEn: '9. Return / Inspection Claim Window After Receipt (Days)',
    hint: 'B2B 工业品通常约定到货验收期限',
    hintEn: 'Inspection window after cargo delivery',
    placeholder: '待站长填写（如：签收后 7 天或 14 天内提出书面异议）',
    placeholderEn: 'Owner input (e.g. Within 7 or 14 calendar days after receipt)',
    suggestions: ['Within 7 calendar days after receipt', 'Within 14 calendar days after receipt'],
  },
  {
    id: 'return_shipping_refund',
    page: 'Returns & Warranty (ID 32811)',
    label: '10. 退货运费承担与退款到账天数',
    labelEn: '10. Return Freight Responsibility & Refund Processing Days',
    hint: '区分“买方选错型号”与“卖方发错/质量缺陷”',
    hintEn: 'Distinguish between buyer ordering error vs. seller shipping defect',
    placeholder: '待站长填写（如：发错货由我方承担，买方选错由买方承担；验收后 7-14 个工作日原路退款）',
    placeholderEn: 'Owner input (e.g. Seller covers seller-error; refunds in 7–14 business days)',
    suggestions: ['Seller covers return shipping for defective/wrongly shipped items; buyer covers buyer-error returns. Refunds processed within 7–14 business days'],
  },
  {
    id: 'warranty_period',
    page: 'Returns & Warranty (ID 32811)',
    label: '11. 质保期（几个月）及易损件排除说明',
    labelEn: '11. Warranty Period (Months) & Consumable Exclusions',
    hint: '聚氨酯轮子、密封件、接触器触点等易损耗材通常不保自然磨损',
    hintEn: 'Exclude normal wear of PU wheels, tires, seals, and contactor tips',
    placeholder: '待站长填写（如：整机核心部件 12 个月，非易损配件 3-6 个月，聚氨酯轮/密封件等自然磨损除外）',
    placeholderEn: 'Owner input (e.g. 12 months for machines, 3–6 months for non-wear parts)',
    suggestions: ['12 months for complete machine core components; 3–6 months for non-consumable parts (normal wear of wheels, tyres, and seals excluded)'],
  },
  {
    id: 'privacy_retention',
    page: 'Privacy Policy (ID 3)',
    label: '12. 隐私数据保留年限与 Cookie 说明',
    labelEn: '12. Data Retention Period & Session Cookie Notice',
    hint: '注意：主站目前未装弹窗式 Cookie 横幅，切勿写“进站会弹 Cookie 弹窗”',
    hintEn: 'Main site uses essential session cookies without a pop-up banner',
    placeholder: '待站长填写（如：仅使用基础会话 Cookie，业务询盘记录保留 3 年）',
    placeholderEn: 'Owner input (e.g. Essential session cookies only; inquiry records kept 3 years)',
    suggestions: ['Essential session cookies only (no third-party tracking banner); inquiry and order records retained for 3 years'],
  },
  {
    id: 'business_hours',
    page: 'Contact Us (ID 4439)',
    label: '13. 办公时间、时区与邮件/WhatsApp 回复时效',
    labelEn: '13. Business Hours, Timezone & Response SLA',
    hint: '建议注明北京时间（UTC+8）及工作日回复承诺',
    hintEn: 'Specify UTC+8 Beijing Time and business-day response time',
    placeholder: '待站长填写（如：Mon–Fri 09:00–18:00 UTC+8，工作日 24 小时内回复）',
    placeholderEn: 'Owner input (e.g. Mon–Fri 09:00–18:00 UTC+8, reply within 24h)',
    suggestions: ['Monday–Friday 09:00–18:00 (UTC+8, Beijing Time); inquiries answered within 24 business hours'],
  },
]

const CE_ITEMS = [
  { id: '29361', nameCn: '电动前移式叉车 (Electric Reach Forklift)', nameEn: 'Electric Reach Forklift', postId: '29361' },
  { id: '32203', nameCn: '全地形履带蜘蛛吊 (Crawler Spider Crane)', nameEn: 'Crawler Spider Crane', postId: '32203' },
  { id: '32231', nameCn: '玻璃真空吸吊机 A款 (Glass Vacuum Lifter A)', nameEn: 'Glass Vacuum Lifter A', postId: '32231' },
  { id: '32259', nameCn: '玻璃真空吸吊机 B款 (Glass Vacuum Lifter B)', nameEn: 'Glass Vacuum Lifter B', postId: '32259' },
]

function loadDraft() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (!raw) return { policies: {}, ce: {}, accounts: { paypal: '', tawkPageId: '', tawkWidgetId: '' } }
    return JSON.parse(raw)
  } catch {
    return { policies: {}, ce: {}, accounts: { paypal: '', tawkPageId: '', tawkWidgetId: '' } }
  }
}

export default function LaunchReadinessCenter({ lang = 'zh' }) {
  const [open, setOpen] = useState(false)
  const [draft, setDraft] = useState(loadDraft)
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(draft))
    } catch {
      // Ignore storage error
    }
  }, [draft])

  const filledPolicyCount = useMemo(
    () => POLICY_ITEMS.filter((item) => String(draft.policies?.[item.id] || '').trim()).length,
    [draft.policies],
  )
  const filledCeCount = useMemo(
    () => CE_ITEMS.filter((item) => draft.ce?.[item.id]?.status).length,
    [draft.ce],
  )
  const filledAccountCount = useMemo(
    () => [draft.accounts?.paypal, draft.accounts?.tawkPageId].filter((v) => String(v || '').trim()).length,
    [draft.accounts],
  )

  const totalCompleted = filledPolicyCount + filledCeCount + filledAccountCount
  const totalItems = POLICY_ITEMS.length + CE_ITEMS.length + 2

  const updatePolicy = (id, value) => {
    setDraft((prev) => ({
      ...prev,
      policies: { ...(prev.policies || {}), [id]: value },
    }))
  }

  const updateCe = (id, patch) => {
    setDraft((prev) => ({
      ...prev,
      ce: {
        ...(prev.ce || {}),
        [id]: { ...(prev.ce?.[id] || { status: '', certNo: '' }), ...patch },
      },
    }))
  }

  const updateAccount = (field, value) => {
    setDraft((prev) => ({
      ...prev,
      accounts: { ...(prev.accounts || {}), [field]: value },
    }))
  }

  const summaryMarkdown = useMemo(() => {
    const lines = [
      '# ATS 独立站主站收口 · 站长拍板回执单（交给 Antigravity 落地）',
      `> 生成时间：${new Date().toISOString().slice(0, 10)}｜已填 ${totalCompleted} / ${totalItems} 项（未填项保持原样留空，助手绝不代定）`,
      '',
      '## 一、政策页 8 处 [TO BE CONFIRMED] 拍板结果（共 13 小项）',
    ]
    for (const item of POLICY_ITEMS) {
      const val = String(draft.policies?.[item.id] || '').trim()
      lines.push(`- **${item.label}**（${item.page}）：${val || '[保持留空 · 暂不定稿]'}`)
    }
    lines.push('', '## 二、4 件商品 CE Certified 证书核实结果')
    for (const ce of CE_ITEMS) {
      const entry = draft.ce?.[ce.id]
      if (!entry?.status) {
        lines.push(`- **商品 ID ${ce.postId}（${ce.nameCn}）**：[未勾选 · 暂不动]`)
      } else if (entry.status === 'yes') {
        lines.push(`- **商品 ID ${ce.postId}（${ce.nameCn}）**：✅ 有证书（证书号：${entry.certNo || '待补证书号'}）→ 保留 CE 描述`)
      } else {
        lines.push(`- **商品 ID ${ce.postId}（${ce.nameCn}）**：❌ 暂无证书 → 从标题与正文中清除无依据的 "CE Certified" 字样`)
      }
    }
    lines.push('', '## 三、收款与在线客服账号')
    lines.push(`- **企业 PayPal 账号主体**：${String(draft.accounts?.paypal || '').trim() || '[待注册]'}`)
    lines.push(`- **tawk.to Page ID / Widget ID**：${String(draft.accounts?.tawkPageId || '').trim() || '[待提供]'} / ${String(draft.accounts?.tawkWidgetId || '').trim() || '[待提供]'}`)
    return lines.join('\n')
  }, [draft, totalCompleted, totalItems])

  const deliveryResult = useMemo(
    () =>
      buildWpPolicyDeliveryScript({
        draft,
        policyItems: POLICY_ITEMS,
        ceItems: CE_ITEMS,
      }),
    [draft],
  )

  const triggerTextDownload = (content, filename, mimeType = 'text/plain;charset=utf-8;') => {
    const blob = new Blob([content], { type: mimeType })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  }

  const handleCopySummary = async () => {
    try {
      await navigator.clipboard.writeText(summaryMarkdown)
      setCopied(true)
      setTimeout(() => setCopied(false), 2200)
    } catch {
      setCopied(false)
    }
  }

  const handleDownloadReceiptMd = () => {
    triggerTextDownload(summaryMarkdown, 'ATS_Owner_Launch_Decisions_Receipt.md', 'text/markdown;charset=utf-8;')
  }

  const handleDownloadDeliveryPhp = () => {
    triggerTextDownload(deliveryResult.phpScript, 'ats_apply_owner_launch_decisions.php', 'text/x-php;charset=utf-8;')
  }

  return (
    <section
      className="readiness-banner"
      aria-label={
        lang === 'en'
          ? 'WordPress Main Site Stage-3 Owner Checklist'
          : 'WordPress 主站阶段三收口与待拍板工作台'
      }
    >
      <div className="readiness-bar">
        <div className="readiness-bar-left">
          <span className="readiness-badge">
            {lang === 'zh' ? '主站阶段 3 收口工具' : 'MAIN SITE STAGE-3 CHECKLIST'}
          </span>
          <strong>
            {lang === 'zh'
              ? `WordPress 主站待站长拍板清单（8 处政策条款 + 4 件 CE 证书 + 客服 ID）：当前已填 ${totalCompleted} / ${totalItems} 项`
              : `WordPress Main Site Owner Sign-Off Checklist (8 Policy Placeholders + 4 CE Checks + Live Chat ID): ${totalCompleted} / ${totalItems} filled`}
          </strong>
        </div>

        <div className="readiness-bar-actions">
          <button
            type="button"
            className="gov-action-btn export"
            onClick={handleDownloadDeliveryPhp}
          >
            {lang === 'zh'
              ? '下载阶段三拍板执行脚本 (.php)'
              : 'Download Stage-3 Execution Script (.php)'}
          </button>

          <button
            type="button"
            className="gov-action-btn"
            onClick={handleDownloadReceiptMd}
          >
            {lang === 'zh' ? '下载回执单 (.md)' : 'Download Receipt (.md)'}
          </button>

          <button
            type="button"
            className="gov-action-btn"
            onClick={handleCopySummary}
          >
            {copied
              ? lang === 'zh'
                ? '✓ 已复制站长回执单'
                : '✓ Copied Receipt'
              : lang === 'zh'
                ? '一键复制《站长拍板回执单》'
                : 'Copy Owner Sign-Off Receipt'}
          </button>

          <button
            type="button"
            className="gov-action-btn primary"
            onClick={() => setOpen((prev) => !prev)}
          >
            {open
              ? lang === 'zh'
                ? '收起待拍板工作台 ▲'
                : 'Hide Owner Checklist ▲'
              : lang === 'zh'
                ? '打开《待拍板勾选表》在线填写 ▼'
                : 'Open Owner Sign-Off Checklist ▼'}
          </button>
        </div>
      </div>

      {open && (
        <div className="readiness-body">
          <p className="readiness-intro">
            {lang === 'en' ? (
              <>
                Per <code>AGENTS.md</code> Rule #7: <strong>AI never fabricates or finalizes policy commitments on behalf of the owner</strong>. All fields start blank; unfilled items remain <code>[TO BE CONFIRMED]</code>. Copy the generated receipt and hand it to Antigravity to publish the 4 policy pages on the WordPress site.
              </>
            ) : (
              <>
                说明：严格遵守 <code>AGENTS.md</code> 硬约束第 7 条——<strong>AI 绝不替您伪造或默认定稿任何一项政策承诺</strong>。以下所有输入框初始均为空白；您填哪几项，右侧回执单就生成哪几项，未填项一律保持 <code>[TO BE CONFIRMED]</code> 不动。填好后点击「一键复制《站长拍板回执单》」发给 Antigravity 即可立刻发布主站四份政策页。
              </>
            )}
          </p>

          <div className="readiness-grid">
            <div className="readiness-card">
              <h3>
                {lang === 'en'
                  ? '1. 8 Policy Page [TO BE CONFIRMED] Placeholders (13 Sub-items)'
                  : '一、政策页 8 处 [TO BE CONFIRMED] 填空（拆解为 13 小项）'}
              </h3>
              <div className="policy-form-list">
                {POLICY_ITEMS.map((item) => {
                  const val = draft.policies?.[item.id] || ''
                  return (
                    <div key={item.id} className="policy-field">
                      <div className="policy-field-head">
                        <strong>{lang === 'en' ? item.labelEn : item.label}</strong>
                        <span className="policy-page-tag">{item.page}</span>
                      </div>
                      <small className="policy-hint">{lang === 'en' ? item.hintEn : item.hint}</small>
                      <input
                        type="text"
                        value={val}
                        onChange={(e) => updatePolicy(item.id, e.target.value)}
                        placeholder={lang === 'en' ? item.placeholderEn : item.placeholder}
                      />
                      <div className="policy-suggestions">
                        <span>{lang === 'en' ? 'Sample wording (click to fill):' : '参考写法（点击可填入修改）：'}</span>
                        {item.suggestions.map((sug) => (
                          <button
                            key={sug}
                            type="button"
                            className="policy-sug-chip"
                            onClick={() => updatePolicy(item.id, sug)}
                          >
                            {sug}
                          </button>
                        ))}
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>

            <div className="readiness-side">
              <div className="readiness-card">
                <h3>
                  {lang === 'en'
                    ? '2. Verify "CE Certified" Claims on 4 Products'
                    : '二、4 件商品 CE Certified 证书核实'}
                </h3>
                <p className="muted">
                  {lang === 'en'
                    ? 'Select whether valid CE certificates exist for these 4 items so unverified claims can be removed.'
                    : '主站这 4 件商品标题含 CE Certified。有证书请勾「有」并填证书号；没有请勾「没有」，以便清除无依据承诺。'}
                </p>
                <div className="ce-list">
                  {CE_ITEMS.map((ce) => {
                    const entry = draft.ce?.[ce.id] || { status: '', certNo: '' }
                    return (
                      <div key={ce.id} className="ce-item">
                        <div className="ce-item-title">
                          <span className="sku">ID {ce.postId}</span>
                          <strong>{lang === 'en' ? ce.nameEn : ce.nameCn}</strong>
                        </div>
                        <div className="ce-radios">
                          <button
                            type="button"
                            className={entry.status === 'yes' ? 'chip sub active' : 'chip sub'}
                            onClick={() => updateCe(ce.id, { status: entry.status === 'yes' ? '' : 'yes' })}
                          >
                            {lang === 'en' ? '✓ Has CE Certificate' : '✓ 有 CE 证书'}
                          </button>
                          <button
                            type="button"
                            className={entry.status === 'no' ? 'chip sub active' : 'chip sub'}
                            onClick={() => updateCe(ce.id, { status: entry.status === 'no' ? '' : 'no', certNo: '' })}
                          >
                            {lang === 'en' ? '✕ No Certificate (Remove Claim)' : '✕ 没有（清除标题 CE 字样）'}
                          </button>
                        </div>
                        {entry.status === 'yes' && (
                          <input
                            type="text"
                            className="ce-cert-input"
                            value={entry.certNo || ''}
                            onChange={(e) => updateCe(ce.id, { certNo: e.target.value })}
                            placeholder={lang === 'en' ? 'Certificate No. (Optional)' : '填写 CE 证书编号（选填）'}
                          />
                        )}
                      </div>
                    )
                  })}
                </div>
              </div>

              <div className="readiness-card">
                <h3>
                  {lang === 'en'
                    ? '3. Corporate PayPal & tawk.to Live Chat IDs'
                    : '三、企业 PayPal 与 tawk.to 在线客服 ID'}
                </h3>
                <div className="account-fields">
                  <label>
                    <span>
                      {lang === 'en'
                        ? 'Corporate PayPal Account / Status'
                        : '企业 PayPal 注册邮箱 / 主体状态'}
                    </span>
                    <input
                      type="text"
                      value={draft.accounts?.paypal || ''}
                      onChange={(e) => updateAccount('paypal', e.target.value)}
                      placeholder={
                        lang === 'en'
                          ? 'e.g. Registered under ATS INTERNATIONAL TRADING'
                          : '例如：已注册（企业主体 ATS INTERNATIONAL TRADING）'
                      }
                    />
                  </label>
                  <label>
                    <span>tawk.to Page ID</span>
                    <input
                      type="text"
                      value={draft.accounts?.tawkPageId || ''}
                      onChange={(e) => updateAccount('tawkPageId', e.target.value)}
                      placeholder={lang === 'en' ? 'tawk.to Page ID' : '注册 tawk.to 后获取的 Page ID'}
                    />
                  </label>
                  <label>
                    <span>tawk.to Widget ID</span>
                    <input
                      type="text"
                      value={draft.accounts?.tawkWidgetId || ''}
                      onChange={(e) => updateAccount('tawkWidgetId', e.target.value)}
                      placeholder={lang === 'en' ? 'e.g. default or 1h...' : '默认一般为 1h... 或 default'}
                    />
                  </label>
                </div>
              </div>

              <div className="readiness-card">
                <div className="readiness-preview-head">
                  <h3>
                    {lang === 'en'
                      ? '4. Live Owner Sign-Off Receipt & Delivery Package'
                      : '4. 实时生成的《站长拍板回执单》与交付包'}
                  </h3>
                  <div className="readiness-preview-actions">
                    <button type="button" className="gov-action-btn export" onClick={handleDownloadDeliveryPhp}>
                      {lang === 'en' ? 'Export .php' : '导出 .php 脚本'}
                    </button>
                    <button type="button" className="gov-action-btn" onClick={handleDownloadReceiptMd}>
                      {lang === 'en' ? 'Export .md' : '导出 .md'}
                    </button>
                    <button type="button" className="gov-action-btn primary" onClick={handleCopySummary}>
                      {copied
                        ? lang === 'en'
                          ? '✓ Copied'
                          : '✓ 已复制回执单'
                        : lang === 'en'
                          ? 'Copy Receipt'
                          : '复制回执单文本'}
                    </button>
                  </div>
                </div>
                <pre className="readiness-pre">{summaryMarkdown}</pre>
              </div>
            </div>
          </div>
        </div>
      )}
    </section>
  )
}
