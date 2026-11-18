import { useState } from 'react'
import {
  formatPriceByLang,
  translateCapacity,
  translateCategory,
  translateVehicle,
} from '../config/siteConfig.js'
import { getDisplayProductName } from '../config/quoteExport.js'
import InquiryActions from './InquiryActions.jsx'

const GLOBAL_EXAMPLES_ZH = [
  '电动托盘车用的聚氨酯承重轮有哪些？',
  '适合叉车的轮系配件推荐几个货号',
  '货号 AC15 的参数和价格是多少？',
  '有没有 12V 或 24V 的牵引蓄电池？',
]

const GLOBAL_EXAMPLES_EN = [
  'Which polyurethane load wheels fit an electric pallet truck?',
  'Recommend wheel & castor part numbers for forklifts',
  'What are the specifications and price of AC15?',
  'Do you have 12V or 24V batteries and chargers?',
]

const SKU_EXAMPLES_ZH = [
  '这个件有哪些参数？适用什么车型？',
  '这个件的价格、载重和库存情况？',
]

const SKU_EXAMPLES_EN = [
  'What specifications and reference vehicles are listed for this part?',
  'What is the price, capacity, and availability of this item?',
]

export default function AskAssistant({
  mode = 'global',
  sku = '',
  productName = '',
  activeCategory = '',
  activeVehicle = '',
  lang = 'zh',
  onSelectSku,
  onAddToBasket,
}) {
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  const submitQuestion = async (queryText) => {
    const cleanQ = String(queryText ?? question).trim()
    if (!cleanQ || loading) return

    setQuestion(cleanQ)
    setLoading(true)
    setError('')

    try {
      const response = await fetch('/api/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: cleanQ,
          sku: sku || undefined,
          category: activeCategory || undefined,
          vehicle: activeVehicle || undefined,
        }),
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(
          data.error ||
            (lang === 'en'
              ? `Request failed (HTTP ${response.status})`
              : `请求失败（HTTP ${response.status}）`),
        )
      }
      setResult(data)
    } catch (err) {
      setError(
        err.message ||
          (lang === 'en'
            ? 'Lookup service is temporarily unavailable. Please contact us via email or WhatsApp.'
            : '查询服务暂时忙碌，请直接发邮件或 WhatsApp 联系我们核对。'),
      )
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = (event) => {
    event.preventDefault()
    submitQuestion(question)
  }

  const examples =
    mode === 'sku'
      ? lang === 'en'
        ? SKU_EXAMPLES_EN
        : SKU_EXAMPLES_ZH
      : lang === 'en'
        ? GLOBAL_EXAMPLES_EN
        : GLOBAL_EXAMPLES_ZH

  const recommendedSkus =
    result?.matchedProducts?.map((item) => item.sku).filter(Boolean) || (sku ? [sku] : [])

  return (
    <section
      className={mode === 'sku' ? 'ask-panel sku-mode' : 'ask-panel'}
      aria-label={
        mode === 'sku'
          ? lang === 'en'
            ? `Ask about part ${sku}`
            : `咨询货号 ${sku}`
          : lang === 'en'
            ? 'Part Lookup Assistant'
            : '在线找件与参数查询'
      }
    >
      <div className="ask-header">
        <div className={mode === 'global' ? 'swiss-head-left' : ''}>
          {mode === 'global' && (
            <span className="swiss-section-num" aria-hidden="true">04</span>
          )}
          <div>
            <h2>
              {mode === 'sku'
                ? lang === 'en'
                  ? `Questions about ${sku}?`
                  : `想核对 ${sku} 的规格或适配车型？`
                : lang === 'en'
                  ? 'Not sure about the part number? Describe what you need'
                  : '不知道具体货号？输入部位或车型帮您找'}
            </h2>
            <p className="ask-sub">
              {mode === 'sku'
                ? lang === 'en'
                  ? 'Check recorded dimensions, load capacity, or prepare a direct quote request.'
                  : '直接调取该货号登记的规格、载重与参考车型，方便一键发询价。'
                : lang === 'en'
                  ? 'Type a part name, wheel size, or truck model to match items from our 464-item catalogue.'
                  : '输入配件名称、轮子尺寸或车辆型号，直接从在售目录里筛选对应货号。'}
            </p>
          </div>
        </div>
      </div>

      <form className="ask-form" onSubmit={handleSubmit}>
        <label className="ask-input-wrap">
          <span className="sr-only">
            {lang === 'en' ? 'Enter your part question' : '输入您的配件问题'}
          </span>
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder={
              mode === 'sku'
                ? lang === 'en'
                  ? `Ask about ${sku} specs, material, or quote...`
                  : `询问 ${sku} 的尺寸、材质或库存状态…`
                : lang === 'en'
                  ? 'e.g. Which polyurethane wheel fits a 2T electric pallet truck?'
                  : '例如：电动托盘车用的聚氨酯承重轮有哪些？'
            }
            disabled={loading}
          />
        </label>
        <button
          type="submit"
          className="ask-submit-btn"
          disabled={loading || !question.trim()}
        >
          {loading
            ? lang === 'en'
              ? 'Searching…'
              : '正在查找…'
            : lang === 'en'
              ? 'Find Parts'
              : '查找配件'}
        </button>
      </form>

      <div className="ask-examples" aria-label={lang === 'en' ? 'Common questions' : '常用查询'}>
        <span className="ask-examples-label">
          {lang === 'en' ? 'Common searches:' : '常用查询：'}
        </span>
        {examples.map((item) => (
          <button
            key={item}
            type="button"
            className="ask-example-chip"
            disabled={loading}
            onClick={() => submitQuestion(item)}
          >
            {item}
          </button>
        ))}
      </div>

      {error && (
        <div className="ask-error" role="alert">
          <strong>{lang === 'en' ? 'Notice: ' : '提示：'}</strong>
          <span>{error}</span>
        </div>
      )}

      {result && (
        <div className="ask-result" aria-live="polite">
          <div className="ask-answer-box">
            <div className="ask-answer-meta">
              <strong>{lang === 'en' ? 'Catalog Match Summary' : '目录检索结果'}</strong>
            </div>
            <div className="ask-answer-text preserve-lines">{result.answer}</div>
          </div>

          {Array.isArray(result.matchedProducts) &&
            result.matchedProducts.length > 0 &&
            mode === 'global' && (
              <div className="ask-matched-block">
                <div className="ask-matched-title">
                  <span>
                    {lang === 'en'
                      ? 'Matched items from catalogue'
                      : '匹配到的在售商品'}
                  </span>
                  <small>
                    {lang === 'en'
                      ? `${result.matchedProducts.length} items`
                      : `共 ${result.matchedProducts.length} 件`}
                  </small>
                </div>
                <div className="ask-matched-grid">
                  {result.matchedProducts.map((item) => {
                    const displayTitle = getDisplayProductName(item, lang)
                    return (
                    <div key={item.sku} className="ask-matched-card">
                      <div className="ask-matched-top">
                        <span className="sku">{item.sku}</span>
                        <span className="ask-matched-group">
                          {translateCategory(item.group, lang)}
                        </span>
                      </div>
                      <p className="ask-matched-name" title={displayTitle}>
                        {displayTitle}
                      </p>
                      <div className="ask-matched-tags">
                        <strong>{formatPriceByLang(item.price, lang)}</strong>
                        {item.capacity && (
                          <span>
                            {lang === 'en'
                              ? ` · ${translateCapacity(item.capacity, 'en')}`
                              : ` · 载重 ${item.capacity}`}
                          </span>
                        )}
                        {item.vehicles?.length > 0 && (
                          <span>
                            {lang === 'en'
                              ? ` · ${item.vehicles.map((v) => translateVehicle(v, 'en')).join(', ')}`
                              : ` · ${item.vehicles.join(' / ')}`}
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
                            {lang === 'en' ? 'Details' : '查看详情'}
                          </button>
                        )}
                        {onAddToBasket && (
                          <button
                            type="button"
                            className="ask-matched-btn secondary"
                            onClick={() => onAddToBasket(item)}
                          >
                            {lang === 'en' ? '+ Quote List' : '+ 加入询价'}
                          </button>
                        )}
                      </div>
                    </div>
                    )
                  })}
                </div>
              </div>
            )}

          <InquiryActions
            skus={recommendedSkus}
            productName={
              productName ||
              getDisplayProductName(result.matchedProducts?.[0], lang) ||
              ''
            }
            question={result.question || question}
            uiLang={lang}
            compact={mode === 'sku'}
            title={
              mode === 'sku'
                ? lang === 'en'
                  ? `Request Quote for ${sku}`
                  : `发送 ${sku} 询价`
                : lang === 'en'
                  ? 'Send Quote Request with Selected Part Numbers'
                  : '带以上货号发邮件或 WhatsApp 询价'
            }
          />
        </div>
      )}
    </section>
  )
}
