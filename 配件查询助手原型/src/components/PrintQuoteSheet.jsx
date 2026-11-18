import AtsLogo from './AtsLogo.jsx'
import { buildPrintableQuoteData } from '../config/quoteExport.js'

/**
 * 专用打印 / PDF 报价单视图（仅在浏览器打印 / 另存为 PDF 时呈现，屏幕浏览保持隐藏）
 */
export default function PrintQuoteSheet({
  items = [],
  quoteMeta = {},
  buyerNote = '',
  lang = 'zh',
}) {
  if (!items || items.length === 0) return null

  const quote = buildPrintableQuoteData({
    items,
    quoteMeta,
    buyerNote,
    lang,
  })

  return (
    <section className="print-quote-sheet" aria-hidden="true">
      <header className="print-quote-header">
        <div className="print-brand-col">
          <AtsLogo variant="navy" height={38} />
          <div className="print-company-meta">
            <strong>{quote.official.companyEn}</strong>
            <span>{quote.official.companyCn}</span>
            <span>Wuhan, Hubei, P.R.China</span>
          </div>
        </div>
        <div className="print-doc-col">
          <h1>
            {lang === 'en'
              ? 'REFERENCE QUOTATION & RFQ SHEET'
              : 'ATS 配件参考报价与询价清单'}
          </h1>
          <dl className="print-doc-meta">
            <div>
              <dt>{lang === 'en' ? 'Ref. No.' : '单据编号'}</dt>
              <dd>{quote.quoteNo}</dd>
            </div>
            <div>
              <dt>{lang === 'en' ? 'Date' : '制表日期'}</dt>
              <dd>{quote.date}</dd>
            </div>
            <div>
              <dt>Email</dt>
              <dd>{quote.official.email}</dd>
            </div>
            <div>
              <dt>WhatsApp</dt>
              <dd>{quote.official.whatsappDisplay}</dd>
            </div>
          </dl>
        </div>
      </header>

      <div className="print-buyer-grid">
        <div>
          <span>{lang === 'en' ? 'CUSTOMER / COMPANY' : '客户 / 公司抬头'}</span>
          <strong>{quote.customerCompany || (lang === 'en' ? 'To Be Specified' : '待填写')}</strong>
        </div>
        <div>
          <span>{lang === 'en' ? 'DESTINATION / TERMS' : '收货国家 / 贸易术语'}</span>
          <strong>{quote.destination || (lang === 'en' ? 'To Be Confirmed' : '待确认')}</strong>
        </div>
        <div>
          <span>{lang === 'en' ? 'LINE ITEMS / TOTAL QTY' : '清单款数 / 总件数'}</span>
          <strong>
            {quote.totalItems} SKU / {quote.totalQty} {lang === 'en' ? 'pcs' : '件'}
          </strong>
        </div>
      </div>

      <table className="print-quote-table">
        <thead>
          <tr>
            <th>{lang === 'en' ? '#' : '序号'}</th>
            <th>{lang === 'en' ? 'Part Number (SKU)' : '货号 (SKU)'}</th>
            <th>{lang === 'en' ? 'Item Description' : '商品名称与参考描述'}</th>
            <th className="num">{lang === 'en' ? 'Qty' : '数量'}</th>
            <th className="num">{lang === 'en' ? 'Unit Ref. (USD)' : '参考单价'}</th>
            <th className="num">{lang === 'en' ? 'Subtotal (USD)' : '参考小计'}</th>
          </tr>
        </thead>
        <tbody>
          {quote.rows.map((row) => (
            <tr key={row.sku}>
              <td className="num">{String(row.index).padStart(2, '0')}</td>
              <td className="mono">{row.sku}</td>
              <td>
                <div className="print-item-name">{row.name}</div>
                {row.rawName && row.rawName !== row.name && (
                  <div className="print-item-sub">{row.rawName}</div>
                )}
              </td>
              <td className="num">{row.qty}</td>
              <td className="num">{row.unitPriceText}</td>
              <td className="num">{row.lineSubtotalText}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <td colSpan={3}>
              {lang === 'en'
                ? 'Estimated Reference Subtotal (Excl. Freight & Duties)'
                : '目录参考合计金额（不含国际运费与目的国税费）'}
              {quote.unpricedCount > 0 && (
                <span className="print-tbd-note">
                  {lang === 'en'
                    ? ` · ${quote.unpricedCount} item(s) awaiting manual pricing`
                    : ` · 另含 ${quote.unpricedCount} 款待人工核价`}
                </span>
              )}
            </td>
            <td className="num">{quote.totalQty}</td>
            <td className="num">—</td>
            <td className="num total">{quote.estimatedSubtotalText}</td>
          </tr>
        </tfoot>
      </table>

      {quote.buyerNote && (
        <div className="print-buyer-note">
          <strong>{lang === 'en' ? 'Notes / Fitment Remarks: ' : '补充说明 / 车型备注：'}</strong>
          <span>{quote.buyerNote}</span>
        </div>
      )}

      <footer className="print-quote-footer">
        <p>
          {lang === 'en'
            ? 'Notice: Catalog unit prices and vehicle matches are for reference only. Exact fitment, volume pricing, current stock, and lead time are subject to official confirmation by ATS INTERNATIONAL TRADING via email or WhatsApp.'
            : '说明：本清单所列单价与适用车型均为目录参考值；精确安装尺寸、阶梯批量价、实时库存与交期均以武汉艾特斯进出口贸易有限公司（ATS）官方邮件或 WhatsApp 人工确认为准。'}
        </p>
        <div className="print-footer-contact">
          <span>Email: {quote.official.email}</span>
          <span>WhatsApp: {quote.official.whatsappDisplay}</span>
        </div>
      </footer>
    </section>
  )
}
