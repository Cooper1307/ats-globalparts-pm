import { useState } from 'react'
import { OFFICIAL_CONTACT, buildInquiryLinks, detectQuestionLang } from '../config/siteConfig.js'

export default function InquiryActions({
  skus = [],
  productName = '',
  question = '',
  uiLang = '',
  compact = false,
  title = '',
}) {
  const [copied, setCopied] = useState(false)
  const lang = uiLang || (question ? detectQuestionLang(question) : 'zh')
  const inquiry = buildInquiryLinks({ skus, productName, question, lang })

  const displayTitle =
    title ||
    (lang === 'en'
      ? 'Request a Quote & Confirm Fitment'
      : '发件号询价与核对规格')

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(
        `${inquiry.summaryText}\n\nEmail: ${OFFICIAL_CONTACT.email}\nWhatsApp: ${OFFICIAL_CONTACT.whatsappDisplay}`,
      )
      setCopied(true)
      setTimeout(() => setCopied(false), 2200)
    } catch {
      setCopied(false)
    }
  }

  return (
    <section
      className={compact ? 'inquiry-box compact' : 'inquiry-box'}
      aria-label={displayTitle}
    >
      <div className="inquiry-head">
        <h4>{displayTitle}</h4>
        {inquiry.skus.length > 0 && (
          <span className="inquiry-sku-pill" title={inquiry.skus.join(', ')}>
            {lang === 'en' ? 'SKU: ' : '货号：'}
            {inquiry.skus.slice(0, 3).join(', ')}
            {inquiry.skus.length > 3
              ? lang === 'en'
                ? ` (+${inquiry.skus.length - 3} more)`
                : ` 等 ${inquiry.skus.length} 件`
              : ''}
          </span>
        )}
      </div>

      <p className="inquiry-desc">
        {lang === 'en'
          ? 'Send us the SKU(s), quantity, and destination port. We will verify stock, exact dimensions, and reply with a formal quote.'
          : '点击下方按钮会自动带入当前货号；告知您的采购数量或设备型号，我们核实库存、尺寸和交期后给您报价。'}
      </p>

      <div className="inquiry-buttons">
        <a
          className="inquiry-btn whatsapp"
          href={inquiry.whatsappUrl}
          target="_blank"
          rel="noopener noreferrer"
          aria-label={`WhatsApp ${inquiry.skus.join(' ')}`}
        >
          <span>{lang === 'en' ? 'Quote via WhatsApp' : 'WhatsApp 询价'}</span>
          <small>{OFFICIAL_CONTACT.whatsappDisplay}</small>
        </a>

        <a
          className="inquiry-btn email"
          href={inquiry.mailtoUrl}
          aria-label={`Email ${OFFICIAL_CONTACT.email}`}
        >
          <span>{lang === 'en' ? 'Quote via Email' : '发邮件询价'}</span>
          <small>{OFFICIAL_CONTACT.email}</small>
        </a>

        <button
          type="button"
          className="inquiry-btn copy"
          onClick={handleCopy}
        >
          <span>
            {copied
              ? lang === 'en'
                ? 'Copied ✓'
                : '已复制 ✓'
              : lang === 'en'
                ? 'Copy Inquiry Text'
                : '复制询价内容'}
          </span>
          <small>
            {copied
              ? lang === 'en'
                ? 'Ready to paste'
                : '可直接粘贴发送'
              : lang === 'en'
                ? 'With SKU & contact info'
                : '含货号与联系方式'}
          </small>
        </button>
      </div>
    </section>
  )
}
