import { useState } from 'react'
import { OFFICIAL_CONTACT, buildBatchInquiryLinks, formatPrice } from '../config/siteConfig.js'
import {
  buildPrintableQuoteData,
  buildQuoteCsvContent,
  getDisplayProductName,
} from '../config/quoteExport.js'

export default function InquiryBasketDrawer({
  open,
  items = [],
  lang = 'zh',
  quoteMeta = { customerCompany: '', destination: '' },
  onUpdateQuoteMeta,
  buyerNote = '',
  onChangeBuyerNote,
  onClose,
  onUpdateQty,
  onRemoveItem,
  onClearBasket,
  onInspectSku,
}) {
  const [copied, setCopied] = useState(false)
  const [exportedCsv, setExportedCsv] = useState(false)

  if (!open) return null

  const batch = buildBatchInquiryLinks({ items, buyerNote, lang })
  const quoteSummary = buildPrintableQuoteData({ items, quoteMeta, buyerNote, lang })

  const handleCopyBatch = async () => {
    try {
      await navigator.clipboard.writeText(
        `${batch.summaryText}\n\nEmail: ${OFFICIAL_CONTACT.email}\nWhatsApp: ${OFFICIAL_CONTACT.whatsappDisplay}`,
      )
      setCopied(true)
      setTimeout(() => setCopied(false), 2200)
    } catch {
      setCopied(false)
    }
  }

  const handleDownloadCsv = () => {
    const csv = buildQuoteCsvContent({
      items,
      quoteMeta,
      buyerNote,
      lang,
    })
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    const dateTag = new Date().toISOString().slice(0, 10).replace(/-/g, '')
    link.href = url
    link.download = `ATS_Quote_${dateTag}_${items.length}_SKUs.csv`
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
    setExportedCsv(true)
    setTimeout(() => setExportedCsv(false), 2400)
  }

  const handlePrintPdfQuote = () => {
    window.print()
  }

  return (
    <div className="drawer-backdrop" onMouseDown={onClose}>
      <aside
        className="drawer basket-drawer"
        onMouseDown={(e) => e.stopPropagation()}
        aria-label={lang === 'zh' ? '询价单' : 'Quote List'}
      >
        <div className="drawer-head">
          <div>
            <span className="eyebrow">
              {lang === 'zh' ? '多件合并询价与本地导出' : 'Batch RFQ & Local Export'}
            </span>
            <h2>
              {lang === 'zh'
                ? `询价单（已选 ${items.length} 款）`
                : `Quote List (${items.length} items)`}
            </h2>
          </div>
          <button
            type="button"
            className="close-button"
            onClick={onClose}
            aria-label={lang === 'zh' ? '关闭询价单' : 'Close quote list'}
          >
            ×
          </button>
        </div>

        <div className="drawer-body">
          {items.length === 0 ? (
            <div className="basket-empty">
              <p>
                {lang === 'zh'
                  ? '询价单还是空的。浏览目录时点击商品卡片上的「加入询价」，可以把需要的配件汇总到这里，支持直接导出 Excel 报价表（CSV）、另存 PDF 报价单，或发送至 WhatsApp/邮件。'
                  : 'Your quote list is empty. Click "Request Quote" on any item to collect part numbers for local CSV / PDF export or direct WhatsApp / Email inquiry.'}
              </p>
            </div>
          ) : (
            <>
              <div className="basket-toolbar">
                <span>
                  {lang === 'zh'
                    ? `共 ${batch.totalItems} 款 · ${batch.totalQty} 件 · 参考金额 ${quoteSummary.estimatedSubtotalText}`
                    : `${batch.totalItems} SKUs · ${batch.totalQty} pcs · Ref. ${quoteSummary.estimatedSubtotalText}`}
                </span>
                <button
                  type="button"
                  className="clear-button"
                  onClick={onClearBasket}
                >
                  {lang === 'zh' ? '清空列表' : 'Clear all'}
                </button>
              </div>

              <ul className="basket-list">
                {items.map((item) => {
                  const displayName = getDisplayProductName(item, lang)
                  return (
                    <li key={item.sku} className="basket-item">
                      <div className="basket-item-info">
                        <div className="basket-item-top">
                          <button
                            type="button"
                            className="basket-sku-link"
                            onClick={() => onInspectSku?.(item.sku)}
                          >
                            {item.sku}
                          </button>
                          <span className="basket-item-price">
                            {formatPrice(item.price, lang === 'zh' ? '价格待确认' : 'Price on Request')}
                          </span>
                        </div>
                        <p className="basket-item-name" title={displayName}>{displayName}</p>
                      </div>

                      <div className="basket-item-actions">
                        <div className="qty-stepper" aria-label={`${item.sku} 数量`}>
                          <button
                            type="button"
                            onClick={() => onUpdateQty(item.sku, Math.max(1, (item.qty || 1) - 1))}
                            aria-label={`减少 ${item.sku} 数量`}
                          >
                            −
                          </button>
                          <span>{item.qty || 1}</span>
                          <button
                            type="button"
                            onClick={() => onUpdateQty(item.sku, (item.qty || 1) + 1)}
                            aria-label={`增加 ${item.sku} 数量`}
                          >
                            +
                          </button>
                        </div>
                        <button
                          type="button"
                          className="basket-remove-btn"
                          onClick={() => onRemoveItem(item.sku)}
                          aria-label={`移除 ${item.sku}`}
                        >
                          {lang === 'zh' ? '移除' : 'Remove'}
                        </button>
                      </div>
                    </li>
                  )
                })}
              </ul>

              <div className="basket-quote-fields">
                <label className="basket-meta-field">
                  <span>{lang === 'zh' ? '客户 / 公司抬头（选填，导出报价单用）' : 'Customer / Company Name (Optional)'}</span>
                  <input
                    type="text"
                    value={quoteMeta.customerCompany || ''}
                    onChange={(e) => onUpdateQuoteMeta?.({ customerCompany: e.target.value })}
                    placeholder={lang === 'zh' ? '例如：Nordic Logistics GmbH' : 'e.g. Nordic Logistics GmbH'}
                  />
                </label>
                <label className="basket-meta-field">
                  <span>{lang === 'zh' ? '目的港 / 贸易术语（选填）' : 'Destination / Terms (Optional)'}</span>
                  <input
                    type="text"
                    value={quoteMeta.destination || ''}
                    onChange={(e) => onUpdateQuoteMeta?.({ destination: e.target.value })}
                    placeholder={lang === 'zh' ? '例如：Rotterdam, CIF 或 EXW Wuhan' : 'e.g. Rotterdam, CIF or EXW Wuhan'}
                  />
                </label>
              </div>

              <label className="basket-note-box">
                <span>
                  {lang === 'zh'
                    ? '补充说明（选填：车辆品牌型号、尺寸要求或备注）'
                    : 'Additional Notes (Optional: vehicle model, specs, or remarks)'}
                </span>
                <textarea
                  rows={2}
                  value={buyerNote}
                  onChange={(e) => onChangeBuyerNote?.(e.target.value)}
                  placeholder={
                    lang === 'zh'
                      ? '例如：适配 2T 电动托盘车，请核对轴承内径并报含运费价格…'
                      : 'e.g. For 2T electric pallet truck, please confirm bearing bore and shipping cost...'
                  }
                />
              </label>

              <section className="local-export-box" aria-label={lang === 'zh' ? '本地导出报价单' : 'Local Quote Export'}>
                <div className="local-export-head">
                  <strong>{lang === 'zh' ? '本地导出正式报价单' : 'Local Quote File Export'}</strong>
                  <span className="local-export-ref">{quoteSummary.quoteNo}</span>
                </div>
                <div className="local-export-actions">
                  <button
                    type="button"
                    className="local-export-btn primary"
                    onClick={handleDownloadCsv}
                  >
                    <span>
                      {exportedCsv
                        ? (lang === 'zh' ? '已下载报价表 ✓' : 'CSV Downloaded ✓')
                        : (lang === 'zh' ? '导出报价表 (.csv)' : 'Export Quote (.csv)')}
                    </span>
                    <small>{lang === 'zh' ? 'Excel 直接打开不乱码' : 'UTF-8 CSV for Excel'}</small>
                  </button>
                  <button
                    type="button"
                    className="local-export-btn"
                    onClick={handlePrintPdfQuote}
                  >
                    <span>{lang === 'zh' ? '导出 PDF 报价单' : 'Save PDF Quote'}</span>
                    <small>{lang === 'zh' ? '排版印刷级单据 · 另存PDF' : 'Print-ready sheet / PDF'}</small>
                  </button>
                </div>
              </section>

              <section className="inquiry-box" aria-label="发送询价单">
                <div className="inquiry-head">
                  <h4>
                    {lang === 'zh'
                      ? '直接发送给 ATS 官方团队核价'
                      : 'Send Directly to ATS Official Team'}
                  </h4>
                </div>
                <p className="inquiry-desc">
                  {lang === 'zh'
                    ? '点击下方按钮将自动汇总上方全部货号、数量和补充说明，直接通过 WhatsApp 或邮件发给我们。'
                    : 'Send all selected part numbers, quantities, and notes via WhatsApp or Email for final confirmation.'}
                </p>
                <div className="inquiry-buttons">
                  <a
                    className="inquiry-btn whatsapp"
                    href={batch.whatsappUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    <span>{lang === 'zh' ? 'WhatsApp 发送询价单' : 'Send via WhatsApp'}</span>
                    <small>{OFFICIAL_CONTACT.whatsappDisplay}</small>
                  </a>
                  <a
                    className="inquiry-btn email"
                    href={batch.mailtoUrl}
                  >
                    <span>{lang === 'zh' ? '发邮件询价' : 'Send via Email'}</span>
                    <small>{OFFICIAL_CONTACT.email}</small>
                  </a>
                  <button
                    type="button"
                    className="inquiry-btn copy"
                    onClick={handleCopyBatch}
                  >
                    <span>
                      {copied
                        ? (lang === 'zh' ? '已复制 ✓' : 'Copied ✓')
                        : (lang === 'zh' ? '复制整单内容' : 'Copy Quote List')}
                    </span>
                    <small>{lang === 'zh' ? '含全部货号与数量' : 'Includes all SKUs & qty'}</small>
                  </button>
                </div>
              </section>
            </>
          )}
        </div>
      </aside>
    </div>
  )
}

