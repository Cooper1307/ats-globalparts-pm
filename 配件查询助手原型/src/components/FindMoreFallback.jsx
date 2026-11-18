import {
  OFFICIAL_CONTACT,
  formatPriceByLang,
  translateCapacity,
  translateCategory,
  translateSubCategory,
  translateVehicle,
} from '../config/siteConfig.js'
import { getDisplayProductName } from '../config/quoteExport.js'
import InquiryActions from './InquiryActions.jsx'

export default function FindMoreFallback({
  keyword = '',
  findMore = null,
  lang = 'zh',
  onSelectSku,
  onAddToBasket,
  onResetFilters,
}) {
  const suggestions = findMore?.suggestions || []
  const queryText = findMore?.query || keyword

  return (
    <section
      className="find-more-panel"
      aria-label={
        lang === 'en'
          ? 'Alternative Parts & Custom Sourcing'
          : '相近配件推荐与人工核查'
      }
    >
      <div className="find-more-head">
        <div>
          <h2>
            {lang === 'zh'
              ? `未找到与「${queryText || '当前筛选条件'}」完全一致的货号`
              : `No exact match found for "${queryText || 'current filters'}"`}
          </h2>
          <p>
            {lang === 'zh'
              ? '叉车与托盘搬运车配件常有新旧批次号或跨品牌通用型号。下面为您列出了规格相近的在售商品；您也可以直接把件号或旧件照片发给我们，由业务员帮您查库存和替代件。'
              : 'Forklift and pallet truck parts often have cross-brand or updated OEM numbers. Below are the closest items in our catalogue, or you can send us your part number or old part photo to check availability.'}
          </p>
        </div>
        {onResetFilters && (
          <button type="button" className="clear-button" onClick={onResetFilters}>
            {lang === 'zh' ? '清除筛选查看全部商品' : 'Clear filters & view all'}
          </button>
        )}
      </div>

      {suggestions.length > 0 && (
        <div className="find-more-suggestions">
          <div className="find-more-subhead">
            <strong>
              {lang === 'zh'
                ? '相近规格或同部位在售商品'
                : 'Closest Items in Catalogue'}
            </strong>
            <small>
              {lang === 'zh'
                ? '点击可查看详情或加入询价单对比'
                : 'Click to view details or add to quote list'}
            </small>
          </div>

          <div className="ask-matched-grid">
            {suggestions.map((item) => {
              const displayTitle = getDisplayProductName(item, lang)
              return (
              <div key={item.sku} className="ask-matched-card">
                <div className="ask-matched-top">
                  <span className="sku">{item.sku}</span>
                  <span className="ask-matched-group">
                    {translateCategory(item.group, lang)}
                  </span>
                </div>
                <p className="ask-matched-name" title={displayTitle}>{displayTitle}</p>
                <div className="ask-matched-tags">
                  <strong>{formatPriceByLang(item.price, lang)}</strong>
                  {item.subCategory && (
                    <span>{translateSubCategory(item.subCategory, lang)}</span>
                  )}
                  {item.capacity && (
                    <span>
                      {lang === 'en'
                        ? translateCapacity(item.capacity, 'en')
                        : `载重 ${item.capacity}`}
                    </span>
                  )}
                  {item.vehicles?.length > 0 && (
                    <span>
                      {item.vehicles.map((v) => translateVehicle(v, lang)).join(' / ')}
                    </span>
                  )}
                </div>
                <div className="ask-matched-actions">
                  {onSelectSku && (
                    <button
                      type="button"
                      className="ask-matched-btn"
                      onClick={() => onSelectSku(item.sku)}
                    >
                      {lang === 'zh' ? '查看详情' : 'Details'}
                    </button>
                  )}
                  {onAddToBasket && (
                    <button
                      type="button"
                      className="ask-matched-btn secondary"
                      onClick={() => onAddToBasket(item)}
                    >
                      {lang === 'zh' ? '+ 加入询价' : '+ Quote'}
                    </button>
                  )}
                </div>
              </div>
              )
            })}
          </div>
        </div>
      )}

      <div className="find-more-sourcing">
        <div className="find-more-subhead">
          <strong>
            {lang === 'zh'
              ? `发件号「${queryText || '待查型号'}」请业务员帮您查`
              : `Ask Us to Check "${queryText || 'Your Part Number'}"`}
          </strong>
          <small>
            {OFFICIAL_CONTACT.email} · WhatsApp {OFFICIAL_CONTACT.whatsappDisplay}
          </small>
        </div>

        <InquiryActions
          skus={[
            lang === 'en'
              ? `Part Inquiry: ${queryText || 'TBD'}`
              : `待查件号: ${queryText || '待提供'}`,
          ]}
          uiLang={lang}
          question={
            lang === 'zh'
              ? `您好，我在目录里搜索「${queryText}」，请帮我查一下是否有现货、替代型号及报价。`
              : `Hello, I searched for "${queryText}" on your site. Please help check stock availability, compatible alternatives, and pricing.`
          }
          title={
            lang === 'zh'
              ? `带件号「${queryText || '待查型号'}」发给业务员核查`
              : `Send "${queryText || 'Part Inquiry'}" to Our Team`
          }
        />
      </div>
    </section>
  )
}
