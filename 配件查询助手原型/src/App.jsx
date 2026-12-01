import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  OFFICIAL_CONTACT,
  formatPriceByLang,
  parseCleanSpecs,
  capacityMatches,
  translateCapacity,
  translateCategory,
  translateSubCategory,
  translateVehicle,
  findCrossLinkedProducts,
  buildProductJsonLd,
  buildFindMoreFallback,
} from './config/siteConfig.js'
import { getDisplayProductName } from './config/quoteExport.js'
import AtsLogo from './components/AtsLogo.jsx'
import AskAssistant from './components/AskAssistant.jsx'
import VisualPartLookupModal from './components/VisualPartLookupModal.jsx'
import { mergeBasketItems } from './config/buyerWorkflow.js'
import BatchSkuLookupModal from './components/BatchSkuLookupModal.jsx'
import InquiryActions from './components/InquiryActions.jsx'
import InquiryBasketDrawer from './components/InquiryBasketDrawer.jsx'
import SpecCompareDrawer from './components/SpecCompareDrawer.jsx'
import PrintQuoteSheet from './components/PrintQuoteSheet.jsx'
import CategoryGovernancePanel from './components/CategoryGovernancePanel.jsx'
import LaunchReadinessCenter from './components/LaunchReadinessCenter.jsx'
import FindMoreFallback from './components/FindMoreFallback.jsx'
import PWAInstallButton, { OfflineIndicator } from './components/PWAInstallButton.jsx'
import { VehicleAndCategoryShowcase, AboutContactSection } from './components/StorefrontShowcase.jsx'

const SEARCH_PRESETS = [
  { labelCn: 'TZ09-D075', labelEn: 'TZ09-D075', value: 'TZ09D075' },
  { labelCn: 'KT 620', labelEn: 'KT 620', value: 'kt620' },
  { labelCn: '6-EVF-59TB', labelEn: '6-EVF-59TB', value: '6EVF59TB' },
  { labelCn: 'PU 承重轮', labelEn: 'PU Load Wheel', value: 'PU wheel' },
  { labelCn: 'AC15', labelEn: 'AC15', value: 'AC15' },
]

const PAGE_SIZE = 24
const BASKET_STORAGE_KEY = 'ats_inquiry_basket_v1'

function loadSavedBasket() {
  try {
    const raw = window.localStorage.getItem(BASKET_STORAGE_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

function ImageWithFallback({ src, alt, lang = 'zh' }) {
  const [failed, setFailed] = useState(false)
  useEffect(() => setFailed(false), [src])
  if (!src || failed) {
    return (
      <div className="image-fallback" role="img" aria-label={alt}>
        <span>{lang === 'en' ? 'No Image' : '暂无图片'}</span>
      </div>
    )
  }
  return (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      referrerPolicy="no-referrer"
      onError={() => setFailed(true)}
    />
  )
}

function DetailDrawer({ sku, lang = 'zh', onClose, onSelectSku, onAddToBasket, basketSkus, staticProducts = [] }) {
  const [detail, setDetail] = useState(null)
  const [error, setError] = useState('')
  const [copiedLink, setCopiedLink] = useState(false)
  const [activeImageIdx, setActiveImageIdx] = useState(0)
  const [detailQty, setDetailQty] = useState(1)

  useEffect(() => {
    if (!sku) return
    let cancelled = false
    setDetail(null)
    setError('')
    setCopiedLink(false)
    setActiveImageIdx(0)
    setDetailQty(1)
    // 静态模式优先：嵌入主站无 Node，/api 会 404；命中本地全量就离线拼详情（同 server.mjs 同构）
    const hit = staticProducts.find(
      (p) => p.sku === sku || String(p.sku || '').toLowerCase() === String(sku).toLowerCase(),
    )
    if (hit) {
      const mapped = staticProducts.map((p) => ({ ...p, group: p.categories }))
      const base = { ...hit, group: hit.categories }
      const crossLinked = findCrossLinkedProducts(mapped, base, 4)
      const jsonLd = buildProductJsonLd(base)
      if (!cancelled) setDetail({ ...base, crossLinked, jsonLd })
      return () => { cancelled = true }
    }
    fetch(`/api/products/${encodeURIComponent(sku)}`)
      .then((response) => {
        if (!response.ok) {
          throw new Error(lang === 'en' ? 'Failed to load product details' : '读取商品详情失败')
        }
        return response.json()
      })
      .then((data) => {
        if (!cancelled) setDetail(data)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
    return () => { cancelled = true }
  }, [sku, lang, staticProducts])

  useEffect(() => {
    const existing = document.getElementById('ats-product-jsonld')
    if (existing) existing.remove()
    if (!detail?.jsonLd) return

    const script = document.createElement('script')
    script.id = 'ats-product-jsonld'
    script.type = 'application/ld+json'
    script.textContent = JSON.stringify(detail.jsonLd)
    document.head.appendChild(script)
    return () => {
      script.remove()
    }
  }, [detail])

  useEffect(() => {
    if (!sku) return
    const onKey = (event) => { if (event.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [sku, onClose])

  const cleanedDesc = useMemo(
    () => parseCleanSpecs(detail?.description || '', lang),
    [detail?.description, lang],
  )

  if (!sku) return null

  const displayTitle = detail ? getDisplayProductName(detail, lang) : sku
  const inBasket = detail ? basketSkus.has(detail.sku) : false
  const crossItems = detail?.crossLinked?.items || []
  const images = Array.isArray(detail?.images) && detail.images.length > 0 ? detail.images : ['']
  const currentImage = images[activeImageIdx] || images[0] || ''

  const handleCopyDeepLink = async () => {
    const url = new URL(window.location.href)
    url.searchParams.set('sku', detail?.sku || sku)
    try {
      await navigator.clipboard.writeText(url.toString())
      setCopiedLink(true)
      setTimeout(() => setCopiedLink(false), 2000)
    } catch {
      setCopiedLink(false)
    }
  }

  return (
    <div className="drawer-backdrop" onMouseDown={onClose}>
      <aside
        className="drawer"
        onMouseDown={(event) => event.stopPropagation()}
        aria-label={lang === 'en' ? 'Product Details' : '商品详情'}
      >
        <div className="drawer-head">
          <div>
            <span className="eyebrow">
              {lang === 'en' ? 'Part Number / SKU' : '商品货号 (SKU)'}
            </span>
            <h2>{detail?.sku || sku}</h2>
          </div>
          <div className="drawer-head-actions">
            <button
              type="button"
              className="share-sku-btn"
              onClick={handleCopyDeepLink}
              title={lang === 'en' ? 'Copy direct link to this item' : '复制此商品链接'}
            >
              {copiedLink
                ? lang === 'en'
                  ? 'Copied ✓'
                  : '已复制 ✓'
                : lang === 'en'
                  ? 'Share Link'
                  : '复制链接'}
            </button>
            <button
              type="button"
              className="close-button"
              onClick={onClose}
              aria-label={lang === 'en' ? 'Close details' : '关闭详情'}
            >
              ×
            </button>
          </div>
        </div>
        {error && <p className="error-banner">{error}</p>}
        {!detail && !error && (
          <p className="muted">
            {lang === 'en' ? 'Loading product specifications…' : '正在读取商品详情…'}
          </p>
        )}
        {detail && (
          <div className="drawer-body">
            <div className="detail-gallery">
              <div className="detail-main-image">
                <ImageWithFallback src={currentImage} alt={displayTitle} lang={lang} />
              </div>
              {images.length > 1 && (
                <div
                  className="detail-thumbs"
                  role="tablist"
                  aria-label={lang === 'en' ? 'Product images' : '商品多角度图片'}
                >
                  {images.slice(0, 6).map((imgUrl, idx) => (
                    <button
                      key={`${imgUrl}-${idx}`}
                      type="button"
                      className={idx === activeImageIdx ? 'detail-thumb active' : 'detail-thumb'}
                      onClick={() => setActiveImageIdx(idx)}
                      aria-label={
                        lang === 'en' ? `Image ${idx + 1}` : `切换第 ${idx + 1} 张图片`
                      }
                    >
                      <ImageWithFallback src={imgUrl} alt={`${detail.sku} ${idx + 1}`} lang={lang} />
                    </button>
                  ))}
                </div>
              )}
            </div>

            <h3>{displayTitle}</h3>
            <div className="detail-price-row">
              <div>
                <div className="detail-price">{formatPriceByLang(detail.price, lang)}</div>
                {cleanedDesc.volumePricing && (
                  <div className="detail-volume-tag">
                    {lang === 'en'
                      ? `Volume tiers: ${cleanedDesc.volumePricing}`
                      : `阶梯参考价：${cleanedDesc.volumePricing}`}
                  </div>
                )}
              </div>
              <div className="detail-buy-controls">
                <div
                  className="qty-stepper"
                  aria-label={lang === 'en' ? 'Quantity' : '采购数量'}
                >
                  <button
                    type="button"
                    onClick={() => setDetailQty((q) => Math.max(1, q - 1))}
                    aria-label={lang === 'en' ? 'Decrease quantity' : '减少数量'}
                  >
                    −
                  </button>
                  <span>{detailQty}</span>
                  <button
                    type="button"
                    onClick={() => setDetailQty((q) => q + 1)}
                    aria-label={lang === 'en' ? 'Increase quantity' : '增加数量'}
                  >
                    +
                  </button>
                </div>
                <button
                  type="button"
                  className={inBasket ? 'basket-add-btn added' : 'basket-add-btn'}
                  onClick={() => onAddToBasket(detail, detailQty)}
                >
                  {inBasket
                    ? lang === 'en'
                      ? `✓ In Quote List (+${detailQty})`
                      : `✓ 已在询价单（+${detailQty}）`
                    : lang === 'en'
                      ? `+ Add to Quote List (${detailQty})`
                      : `+ 加入询价单（${detailQty}件）`}
                </button>
              </div>
            </div>

            <dl className="detail-grid">
              <div>
                <dt>{lang === 'en' ? 'Category' : '所属分类'}</dt>
                <dd>{translateCategory(detail.group, lang)}</dd>
              </div>
              <div>
                <dt>{lang === 'en' ? 'Sub-Category' : '细分品类'}</dt>
                <dd>{translateSubCategory(detail.subCategory, lang)}</dd>
              </div>
              <div>
                <dt>{lang === 'en' ? 'Load Capacity' : '额定载重'}</dt>
                <dd>
                  {detail.capacity
                    ? translateCapacity(detail.capacity, lang)
                    : lang === 'en'
                      ? 'Confirm on quote'
                      : '询价确认'}
                </dd>
              </div>
              <div>
                <dt>{lang === 'en' ? 'Material' : '材质'}</dt>
                <dd>{detail.material || (lang === 'en' ? 'Confirm on quote' : '询价确认')}</dd>
              </div>
              <div>
                <dt>{lang === 'en' ? 'Applicable Vehicle' : '适用车型（参考）'}</dt>
                <dd>
                  {detail.vehicles.length
                    ? detail.vehicles.map((v) => translateVehicle(v, lang)).join(lang === 'en' ? ', ' : '、')
                    : lang === 'en'
                      ? 'Confirm on quote'
                      : '询价确认'}
                </dd>
              </div>
              <div>
                <dt>{lang === 'en' ? 'Availability' : '供货状态'}</dt>
                <dd>
                  {detail.inStock
                    ? lang === 'en'
                      ? 'In Stock'
                      : '常备现货'
                    : lang === 'en'
                      ? 'Confirm on quote'
                      : '询价确认'}
                </dd>
              </div>
            </dl>

            {(detail.wasTitleCleaned || detail.hasUnverifiedCe || (detail.name && detail.name !== displayTitle)) && (
              <details className="detail-raw-title">
                <summary>
                  <span>
                    {lang === 'en'
                      ? 'Original Store Title & Compliance Audit'
                      : '查看店铺原标题与合规清洗标记'}
                  </span>
                  {detail.hasUnverifiedCe && (
                    <span className="detail-ce-flag">
                      {lang === 'en' ? 'CE Pending Verification' : '含待核实 CE 字样'}
                    </span>
                  )}
                </summary>
                <div className="detail-raw-title-body">
                  <p>{detail.name}</p>
                  {detail.titleCleanupFlags?.length > 0 && (
                    <div className="detail-cleanup-tags">
                      {detail.titleCleanupFlags.map((flag) => (
                        <span key={flag} className="cleaning-flag">
                          {flag}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </details>
            )}

            <InquiryActions
              skus={[detail.sku]}
              productName={displayTitle}
              uiLang={lang}
              compact
              title={
                lang === 'en'
                  ? `Request a Quote for ${detail.sku}`
                  : `发送货号 ${detail.sku} 询价`
              }
            />

            {crossItems.length > 0 && (
              <section
                className="crosslink-section"
                aria-label={lang === 'en' ? detail.crossLinked.titleEn : detail.crossLinked.titleCn}
              >
                <div className="crosslink-head">
                  <h4>{lang === 'en' ? detail.crossLinked.titleEn : detail.crossLinked.titleCn}</h4>
                </div>
                <div className="crosslink-grid">
                  {crossItems.map((item) => {
                    const crossTitle = getDisplayProductName(item, lang)
                    return (
                    <div key={item.sku} className="crosslink-card">
                      <div className="crosslink-top">
                        <span className="sku">{item.sku}</span>
                        <span className="group">{translateCategory(item.group, lang)}</span>
                      </div>
                      <p className="crosslink-name" title={crossTitle}>{crossTitle}</p>
                      <div className="crosslink-foot">
                        <strong>{formatPriceByLang(item.price, lang)}</strong>
                        <div className="crosslink-actions">
                          <button
                            type="button"
                            className="ask-matched-btn"
                            onClick={() => onSelectSku?.(item.sku)}
                          >
                            {lang === 'en' ? 'View' : '查看'}
                          </button>
                          <button
                            type="button"
                            className="ask-matched-btn secondary"
                            onClick={() => onAddToBasket(item)}
                          >
                            {lang === 'en' ? '+ Quote' : '+ 询价单'}
                          </button>
                        </div>
                      </div>
                    </div>
                    )
                  })}
                </div>
              </section>
            )}

            <AskAssistant
              key={`${detail.sku}-${lang}`}
              mode="sku"
              sku={detail.sku}
              productName={displayTitle}
              lang={lang}
            />

            {detail.shortDescription && (
              <section className="detail-section">
                <h4>{lang === 'en' ? 'Summary' : '商品简介'}</h4>
                <p>{detail.shortDescription}</p>
              </section>
            )}
            {(cleanedDesc.specs.length > 0 || cleanedDesc.notes.length > 0) && (
              <section className="detail-section">
                <h4>{lang === 'en' ? 'Technical Attributes' : '规格与参数'}</h4>
                {cleanedDesc.specs.length > 0 && (
                  <dl className="detail-spec-table">
                    {cleanedDesc.specs.map((row, idx) => (
                      <div key={`${row.label}-${idx}`} className="detail-spec-row">
                        <dt>{row.label}</dt>
                        <dd>{row.value}</dd>
                      </div>
                    ))}
                  </dl>
                )}
                {cleanedDesc.notes.length > 0 && (
                  <p className="preserve-lines">{cleanedDesc.notes.join('\n')}</p>
                )}
              </section>
            )}

            <p className="detail-note">
              {lang === 'en'
                ? 'Vehicle tags are reference matches based on product titles. Please share your part number or old part photo with us to confirm exact fitment, pricing, and lead time.'
                : '注：页面所列车型为商品标题参考匹配；具体安装尺寸、批量单价与交期请以邮件或 WhatsApp 人工确认为准。'}
            </p>
          </div>
        )}
      </aside>
    </div>
  )
}

export default function App() {
  const [meta, setMeta] = useState(null)
  const [searchInput, setSearchInput] = useState('')
  const [keyword, setKeyword] = useState('')
  const [category, setCategory] = useState('')
  const [subCategory, setSubCategory] = useState('')
  const [vehicle, setVehicle] = useState('')
  const [capacity, setCapacity] = useState('')
  const [governedOnly, setGovernedOnly] = useState(false)
  const [cleanedOnly, setCleanedOnly] = useState(false)
  const [sort, setSort] = useState('relevance')
  const [page, setPage] = useState(1)
  const [result, setResult] = useState({ total: 0, items: [] })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selectedSku, setSelectedSku] = useState(() => {
    const params = new URLSearchParams(window.location.search)
    return params.get('sku') || ''
  })
  const [lang, setLang] = useState(() => {
    // 语言状态也进 URL：?lang=en 直链进入即英文
    const params = new URLSearchParams(window.location.search)
    return params.get('lang') === 'en' ? 'en' : 'zh'
  })
  const [basket, setBasket] = useState(loadSavedBasket)
  const [basketOpen, setBasketOpen] = useState(false)
  const [compareOpen, setCompareOpen] = useState(false)
  const [quoteMeta, setQuoteMeta] = useState({ customerCompany: '', destination: '' })
  const [basketNote, setBasketNote] = useState('')
  const [visualLookupOpen, setVisualLookupOpen] = useState(false)
  const [batchLookupOpen, setBatchLookupOpen] = useState(false)
  // 网址同步：恢复 250ed3b 丢失的能力（筛选/页码/语言写进 URL，可分享、刷新不丢、后退恢复）
  const urlParams = [
    ['q', keyword],
    ['category', category],
    ['subCategory', subCategory],
    ['vehicle', vehicle],
    ['capacity', capacity],
    ['sort', sort === 'relevance' ? '' : sort],
    ['page', String(page)],
    ['lang', lang === 'zh' ? '' : lang],
    ['governedOnly', governedOnly ? '1' : ''],
    ['cleanedOnly', cleanedOnly ? '1' : ''],
  ]
  const [hydrated, setHydrated] = useState(false)
  // 初次挂载：从 URL 恢复筛选状态（只跑一次，在任何 fetch 之前生效）
  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const get = (k, cur) => params.get(k) || cur
    setKeyword(get('q', keyword))
    setSearchInput(get('q', keyword))
    setCategory(get('category', category))
    setSubCategory(get('subCategory', subCategory))
    setVehicle(get('vehicle', vehicle))
    setCapacity(get('capacity', capacity))
    setSort(get('sort', sort) || 'relevance')
    setPage(Math.max(Number(params.get('page')) || 1, 1))
    if (params.get('lang') === 'en') setLang('en')
    if (params.get('governedOnly')) setGovernedOnly(true)
    if (params.get('cleanedOnly')) setCleanedOnly(true)
    setHydrated(true)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    const trimmed = searchInput.trim()
    if (trimmed === keyword) return
    const timer = setTimeout(() => {
      setKeyword(trimmed)
      setPage(1)
    }, 180)
    return () => clearTimeout(timer)
  }, [searchInput, keyword])

  useEffect(() => {
    try {
      window.localStorage.setItem(BASKET_STORAGE_KEY, JSON.stringify(basket))
    } catch {
      // Ignore localStorage quota errors
    }
  }, [basket])

  // 筛选状态变化写回 URL（sku 状态由其专属 effect 维护； hydrated 防止初次挂载覆盖恢复值）
  useEffect(() => {
    if (!hydrated) return
    const url = new URL(window.location.href)
    for (const [key, val] of urlParams) {
      if (val) url.searchParams.set(key, String(val))
      else url.searchParams.delete(key)
    }
    window.history.replaceState({}, '', url.toString())
  }, [...urlParams.map(([, v]) => v), hydrated])

  // 浏览器后退/前进：从地址栏恢复筛选状态
  useEffect(() => {
    const onPop = () => {
      const params = new URLSearchParams(window.location.search)
      setKeyword(params.get('q') || '')
      setSearchInput(params.get('q') || '')
      setCategory(params.get('category') || '')
      setSubCategory(params.get('subCategory') || '')
      setVehicle(params.get('vehicle') || '')
      setCapacity(params.get('capacity') || '')
      setSort(params.get('sort') || 'relevance')
      setPage(Math.max(Number(params.get('page')) || 1, 1))
      setLang(params.get('lang') === 'en' ? 'en' : 'zh')
    }
    window.addEventListener('popstate', onPop)
    return () => window.removeEventListener('popstate', onPop)
  }, [])

  useEffect(() => {
    const url = new URL(window.location.href)
    if (selectedSku) {
      url.searchParams.set('sku', selectedSku)
    } else {
      url.searchParams.delete('sku')
    }
    window.history.replaceState({}, '', url.toString())
  }, [selectedSku])

  useEffect(() => {
    // 静态数据模式：优先读 /assistant/data/（嵌入主站无 Node 服务时的数据源），404 则回落 Node API
    fetch('/assistant/data/meta.json')
      .then((response) => (response.ok ? response.json() : Promise.reject(new Error('no-static'))))
      .then(setMeta)
      .catch(() =>
        fetch('/api/meta')
          .then((response) => response.json())
          .then(setMeta)
          .catch(() =>
            setError(
              lang === 'en'
                ? 'Failed to load catalog metadata. Please check server status.'
                : '无法读取商品目录信息，请检查服务是否启动',
            ),
          ),
      )
  }, [lang])

  // B4 最新上架横滑带：静态模式按 id 倒序取前 8，API 模式走 latest 排序
  const [latest, setLatest] = useState([])
  // VisualPartLookup 静态模式数据源：静态全量 464（非空即启用前端本地规格匹配）
  const [staticProducts, setStaticProducts] = useState([])
  useEffect(() => {
    fetch('/assistant/data/products.json')
      .then((response) => (response.ok ? response.json() : Promise.reject(new Error('no-static'))))
      .then((all) => {
        const sorted = [...all].sort((a, b) => b.id - a.id).slice(0, 8)
        setLatest(sorted)
        setStaticProducts(all)
      })
      .catch(() => {
        const params = new URLSearchParams({ page: '1', pageSize: '8', sort: 'latest', lang })
        fetch(`/api/products?${params}`)
          .then((response) => response.json())
          .then((data) => setLatest(data.items || []))
          .catch(() => {})
      })
  }, [lang])

  useEffect(() => {
    const params = new URLSearchParams({
      page: String(page),
      pageSize: String(PAGE_SIZE),
      sort,
      lang,
    })
    if (keyword) params.set('q', keyword)
    if (category) params.set('category', category)
    if (subCategory) params.set('subCategory', subCategory)
    if (vehicle) params.set('vehicle', vehicle)
    if (capacity) params.set('capacity', capacity)
    if (governedOnly) params.set('governedOnly', '1')
    if (cleanedOnly) params.set('cleanedOnly', '1')

    let cancelled = false
    setLoading(true)
    setError('')

    // 静态数据模式：products.json 全量在前端筛选/排序/分页（嵌入主站档）
    const runStatic = async () => {
      try {
        const response = await fetch('/assistant/data/products.json')
        if (!response.ok) throw new Error('no-static')
        const all = await response.json()
        const kw = keyword.trim().toLowerCase()
        let list = all
        if (kw) {
          list = list.filter((p) =>
            [p.sku, p.name, p.cleanNameEn, p.cleanNameZh, p.categories].some((v) =>
              String(v || '').toLowerCase().includes(kw),
            ),
          )
        }
        if (category) list = list.filter((p) => p.categories === category)
        // 修复：products.json 用的是复数数组 vehicles（单数键不存在，线上筛选必返 0）；
        // 载重按数值比较：2 T / 2000kg / 2t 视同，归一后筛选结果不减少
        if (vehicle) list = list.filter((p) => (p.vehicles || []).includes(vehicle))
        if (capacity) list = list.filter((p) => capacityMatches(p.capacity, capacity))
        if (sort === 'priceAsc') list = [...list].sort((a, b) => a.price - b.price)
        else if (sort === 'priceDesc') list = [...list].sort((a, b) => b.price - a.price)
        else if (sort === 'sku') list = [...list].sort((a, b) => String(a.sku).localeCompare(b.sku))
        else if (sort === 'latest') list = [...list].sort((a, b) => b.id - a.id)
        const size = PAGE_SIZE
        const startIdx = (page - 1) * size
        // 静态模式兜底：搜不到时给站内相近推荐 + 留资卡（形状同 server.mjs，纯站内不涉授权点 B）
        let findMore = null
        if (list.length === 0 && kw) {
          findMore = buildFindMoreFallback(all, {
            query: keyword.trim(),
            category: String(category || ''),
            vehicle: String(vehicle || ''),
            lang,
            limit: 6,
          })
        }
        if (!cancelled) {
          setResult({ total: list.length, items: list.slice(startIdx, startIdx + size), findMore })
          setLoading(false)
        }
      } catch (errStatic) {
        // 静态数据不可用 → 回落 Node API
        fetch(`/api/products?${params}`)
          .then((response) => {
            if (!response.ok) {
              throw new Error(lang === 'en' ? 'Failed to load product list' : '读取商品列表失败')
            }
            return response.json()
          })
          .then((data) => {
            if (!cancelled) {
              setResult(data)
              setLoading(false)
            }
          })
          .catch((err) => {
            if (!cancelled) {
              setError(err.message)
              setLoading(false)
            }
          })
      }
    }
    runStatic()
    return () => { cancelled = true }
  }, [keyword, category, subCategory, vehicle, capacity, governedOnly, cleanedOnly, sort, page, lang])

  const selectCategory = useCallback((nextCategory) => {
    setCategory(nextCategory)
    setSubCategory('')
    setPage(1)
  }, [])

  const selectFilter = useCallback((setter, value) => () => {
    setter(value)
    setPage(1)
  }, [])

  const onSelectChange = useCallback((setter) => (event) => {
    setter(event.target.value)
    setPage(1)
  }, [])

  const onKeywordChange = (event) => {
    setSearchInput(event.target.value)
  }

  const addToBasket = useCallback((product, qtyToAdd = 1) => {
    if (!product?.sku) return
    const delta = Math.max(1, Number(qtyToAdd) || 1)
    setBasket((prev) => {
      const idx = prev.findIndex((item) => item.sku === product.sku)
      if (idx >= 0) {
        const next = [...prev]
        next[idx] = {
          ...next[idx],
          name: product.name || next[idx].name || '',
          cleanNameZh: product.cleanNameZh || next[idx].cleanNameZh || '',
          cleanNameEn: product.cleanNameEn || next[idx].cleanNameEn || '',
          qty: (next[idx].qty || 1) + delta,
        }
        return next
      }
      return [
        ...prev,
        {
          sku: product.sku,
          name: product.name || '',
          cleanNameZh: product.cleanNameZh || '',
          cleanNameEn: product.cleanNameEn || '',
          price: product.price ?? null,
          qty: delta,
        },
      ]
    })
  }, [])
  // 批量货号查询：整批加入询价篮（AI Studio 回流）
  const addBatchToBasket = useCallback((incomingItems = []) => {
    setBasket((prev) => mergeBasketItems(prev, incomingItems))
  }, [])

  const updateBasketQty = useCallback((sku, nextQty) => {
    setBasket((prev) =>
      prev.map((item) =>
        item.sku === sku ? { ...item, qty: Math.max(1, nextQty) } : item,
      ),
    )
  }, [])

  const removeBasketItem = useCallback((sku) => {
    setBasket((prev) => prev.filter((item) => item.sku !== sku))
  }, [])

  const clearBasket = useCallback(() => {
    setBasket([])
  }, [])

  const basketSkus = useMemo(() => new Set(basket.map((item) => item.sku)), [basket])
  const totalBasketQty = useMemo(
    () => basket.reduce((acc, item) => acc + (item.qty || 1), 0),
    [basket],
  )

  const visibleSubCategories = useMemo(() => {
    if (!meta?.subCategories) return []
    if (!category) return meta.subCategories
    return meta.subCategories.filter((item) => item.group === category)
  }, [meta, category])

  const pages = useMemo(
    () => Math.max(1, Math.ceil(result.total / PAGE_SIZE)),
    [result.total],
  )

  return (
    <div className="page-wrapper">
      <OfflineIndicator lang={lang} />

      {/* Top Royal Blue Utility Bar — matching 13_页脚白色logo_首页长图.png */}
      <div className="top-utility-bar">
        <div className="top-utility-inner">
          <div className="top-utility-left">
            <a href="#about-contact">
              {lang === 'en' ? 'Contact Us' : '联系我们'}
            </a>
            <span className="utility-sep">|</span>
            <a href={`mailto:${OFFICIAL_CONTACT.email}`}>{OFFICIAL_CONTACT.email}</a>
            <span className="utility-sep">|</span>
            <a
              href={`https://wa.me/${OFFICIAL_CONTACT.whatsappNumber}`}
              target="_blank"
              rel="noopener noreferrer"
            >
              WhatsApp: {OFFICIAL_CONTACT.whatsappDisplay}
            </a>
          </div>
          <div className="top-utility-right">
            {lang === 'en'
              ? 'Forklift & pallet truck parts · Quotes on request'
              : '叉车与托盘搬运车配件 · 报价请询客服'}
          </div>
        </div>
      </div>

      {/* Main White Header — Clean 3-zone layout matching 15_页头logo未改动.png */}
      <header className="site-header-band">
        <div className="site-header">
          <a href="#top" className="brand" aria-label={OFFICIAL_CONTACT.companyEn}>
            <AtsLogo variant="navy" height={40} />
          </a>

          <nav className="site-nav" aria-label={lang === 'en' ? 'Main Navigation' : '主导航'}>
            <a href="#top">{lang === 'en' ? 'Home' : '首页'}</a>
            <a href="#catalog-section">{lang === 'en' ? 'Shop' : '全部商品'}</a>
            <a href="#vehicle-entry">{lang === 'en' ? 'Shop by Vehicle' : '按车型找件'}</a>
            <a href="#ask-section">{lang === 'en' ? 'Part Lookup' : '在线找件'}</a>
            <a href="#about-contact">{lang === 'en' ? 'Contact Us' : '联系我们'}</a>
          </nav>

          <div className="header-right">
            <div
              className="lang-segmented"
              role="group"
              aria-label={lang === 'en' ? 'Language Switcher' : '语言切换'}
            >
              <button
                type="button"
                className={lang === 'zh' ? 'lang-seg-btn active' : 'lang-seg-btn'}
                onClick={() => setLang('zh')}
              >
                中文
              </button>
              <button
                type="button"
                className={lang === 'en' ? 'lang-seg-btn active' : 'lang-seg-btn'}
                onClick={() => setLang('en')}
              >
                EN
              </button>
            </div>

            <PWAInstallButton lang={lang} />

            <button
              type="button"
              className="basket-trigger-btn"
              onClick={() => setCompareOpen(true)}
              aria-label={lang === 'en' ? 'Compare specs' : '规格对比'}
              style={{ marginRight: 8 }}
            >
              <span>{lang === 'en' ? 'Compare' : '对比'}</span>
            </button>

            <button
              type="button"
              className="basket-trigger-btn"
              onClick={() => setBasketOpen(true)}
              aria-label={lang === 'en' ? 'Open Quote List' : '打开询价单'}
            >
              <span>{lang === 'en' ? 'Quote List' : '询价单'}</span>
              <strong className="basket-count-badge">{totalBasketQty}</strong>
            </button>
          </div>
        </div>
      </header>

      <div className="app-shell" id="top">
        <main>
          {/* B1 顶栏三承诺带（对标 chenkenauto 顶栏，陈述句口径） */}
          <div className="topbar-commit" aria-hidden="true">
            <span>{lang === 'en' ? 'Bilingual catalog · EN / 中文' : '双语目录 · 中英对照'}</span>
            <span>{lang === 'en' ? 'Photo-based part identification' : '旧件拍照核对适配'}</span>
            <span>{lang === 'en' ? 'Quotes replied within 1 business day' : '询价下一工作日回复'}</span>
          </div>
          {/* Swiss Asymmetric Editorial Hero Grid */}
          <section className="swiss-hero" aria-label={lang === 'en' ? 'Storefront Overview' : '首页总览'}>
            <div className="swiss-hero-main">
              <p className="swiss-hero-kicker">
                {lang === 'en'
                  ? 'ATS INTERNATIONAL TRADING · WUHAN, CHINA'
                  : '武汉艾特斯进出口贸易有限公司 · 工业车辆配件目录'}
              </p>
              <h1>
                {lang === 'en'
                  ? 'Forklift & Pallet Truck Parts, Ready to Source'
                  : '叉车与托盘搬运车配件，现货直供'}
              </h1>
              <p className="swiss-hero-desc">
                {lang === 'en'
                  ? 'Replacement parts and handling equipment for forklifts, pallet trucks and warehouse vehicles — covering body & frame parts, polyurethane wheels & castors, handles & controls, electrical & batteries, and complete handling equipment.'
                  : '供应叉车、托盘搬运车及仓储车辆替换配件与搬运整机。目录涵盖车身及车架配件、聚氨酯轮与脚轮、手柄与操纵件、电瓶与电气件，以及搬运整机设备。'}
              </p>
              <div className="swiss-hero-actions">
                <a href="#catalog-section" className="swiss-btn-primary">
                  {lang === 'en' ? 'Browse All SKUs →' : '浏览全部在售货号 →'}
                </a>
                <a href="#ask-section" className="swiss-btn-secondary">
                  {lang === 'en' ? 'Part Lookup by Spec' : '按部位或规格找件'}
                </a>
              </div>
            </div>

            <aside className="swiss-hero-ledger" aria-label={lang === 'en' ? 'Catalogue Index' : '目录索引'}>
              <div className="swiss-ledger-head">
                <span>{lang === 'en' ? 'CATALOGUE SPECIFICATION' : '在售目录索引'}</span>
                <span className="swiss-ledger-code">ATS · {new Date().getFullYear()}</span>
              </div>
              <dl className="swiss-ledger-rows">
                <div>
                  <dt>{lang === 'en' ? 'Indexed Items' : '在售货号总数'}</dt>
                  <dd>{meta?.total ?? 460} SKU</dd>
                </div>
                <div>
                  <dt>{lang === 'en' ? 'Part Categories' : '配件部位分类'}</dt>
                  <dd>{meta?.categories?.length ?? 5} {lang === 'en' ? 'Groups' : '大类'}</dd>
                </div>
                <div>
                  <dt>{lang === 'en' ? 'Vehicle Coverage' : '覆盖车型类别'}</dt>
                  <dd>{meta?.vehicles?.length ?? 5} {lang === 'en' ? 'Types' : '类车辆'}</dd>
                </div>
                <div>
                  <dt>{lang === 'en' ? 'Direct Quote' : '人工核价通道'}</dt>
                  <dd>WhatsApp / Email</dd>
                </div>
              </dl>
            </aside>
          </section>

          <VehicleAndCategoryShowcase
            meta={meta}
            activeVehicle={vehicle}
            activeCategory={category}
            onSelectVehicle={(nextVehicle) => {
              setVehicle(nextVehicle)
              setPage(1)
              if (nextVehicle) {
                document.getElementById('catalog-section')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
              }
            }}
            onSelectCategory={(nextCategory) => {
              selectCategory(nextCategory)
              if (nextCategory) {
                document.getElementById('catalog-section')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
              }
            }}
            lang={lang}
          />

          {/* B4 最新上架横滑带（对标参考站 Hot Selling，无假划线价） */}
          {latest.length > 0 && (
            <section className="latest-rail-section" aria-label={lang === 'en' ? 'Latest Listed' : '最新上架'}>
              <div className="latest-rail-head">
                <span className="swiss-section-num" aria-hidden="true">—</span>
                <h2>{lang === 'en' ? 'Latest Listed' : '最新上架'}</h2>
                <span className="latest-rail-note">
                  {lang === 'en' ? 'most recently added SKUs' : '最近加入目录的货号'}
                </span>
              </div>
              <div className="latest-rail" role="list">
                {latest.map((p) => (
                  <a
                    key={p.sku}
                    role="listitem"
                    className="latest-card"
                    href={`/?sku=${encodeURIComponent(p.sku)}`}
                    onClick={(e) => {
                      e.preventDefault()
                      setSelectedSku(p.sku)
                    }}
                  >
                    <span className="latest-badge">New</span>
                    <span className="latest-card-img">
                      {p.images?.[0] ? <img src={p.images[0]} alt="" loading="lazy" /> : <span className="image-fallback">ATS</span>}
                    </span>
                    <span className="latest-card-sku">{p.sku}</span>
                    <span className="latest-card-name">
                      {(lang === 'en' ? p.cleanNameEn : p.cleanNameZh) || p.name}
                    </span>
                  </a>
                ))}
              </div>
            </section>
          )}

          <section
            id="catalog-section"
            className="filter-panel"
            aria-label={lang === 'en' ? 'Catalog Filters' : '商品筛选'}
          >
            <div className="catalog-section-head swiss-section-head">
              <div className="swiss-head-left">
                <span className="swiss-section-num" aria-hidden="true">03</span>
                <h2>
                  {lang === 'en' ? 'All Products & Replacement Parts' : '在售商品与配件目录'}
                </h2>
              </div>
              <button
                  type="button"
                  className="catalog-batch-btn"
                  onClick={() => setBatchLookupOpen(true)}
                >
                  {lang === 'en' ? 'Batch SKU Lookup' : '批量查货号'}
                </button>
                <span className="catalog-total-note">
                {lang === 'en'
                  ? `${meta?.total ?? 464} items in catalogue`
                  : `共收录 ${meta?.total ?? 464} 件商品`}
              </span>
            </div>

            <div className="search-row">
              <label className="search-box">
                <span className="sr-only">
                  {lang === 'en' ? 'Search catalog' : '搜索商品'}
                </span>
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M10 4a6 6 0 104.47 10.03l4.25 4.25 1.41-1.41-4.25-4.25A6 6 0 0010 4zm0 2a4 4 0 110 8 4 4 0 010-8z" />
                </svg>
                <input
                  type="search"
                  value={searchInput}
                  onChange={onKeywordChange}
                  placeholder={
                    lang === 'en'
                      ? 'Search by part number, SKU (e.g. TZ09-D075, KT 620) or product name…'
                      : '输入件号、货号（如 TZ09-D075、KT 620）或配件名称搜索…'
                  }
                />
              </label>
              <label className="select-box">
                <span>{lang === 'en' ? 'Sort' : '排序'}</span>
                <select value={sort} onChange={onSelectChange(setSort)}>
                  <option value="relevance">{lang === 'en' ? 'Default' : '默认排序'}</option>
                  <option value="priceAsc">{lang === 'en' ? 'Price: Low to High' : '价格从低到高'}</option>
                  <option value="priceDesc">{lang === 'en' ? 'Price: High to Low' : '价格从高到低'}</option>
                  <option value="sku">{lang === 'en' ? 'Part Number (SKU)' : '按货号排序'}</option>
                </select>
              </label>
            </div>

            <div className="search-quick-bar">
              <span className="search-quick-label">
                {lang === 'en' ? 'Popular part numbers:' : '常用货号示例：'}
              </span>
              {SEARCH_PRESETS.map((preset) => (
                <button
                  key={preset.value}
                  type="button"
                  className={searchInput === preset.value ? 'search-preset-chip active' : 'search-preset-chip'}
                  onClick={() => {
                    setSearchInput(preset.value)
                    setKeyword(preset.value)
                    setPage(1)
                  }}
                >
                  {lang === 'en' ? preset.labelEn : preset.labelCn}
                </button>
              ))}
            </div>

            <div className="filter-row">
              <div className="filter-group">
                <span className="filter-label">
                  {lang === 'en' ? 'Part Category' : '商品分类'}
                </span>
                <div className="chips">
                  <button
                    type="button"
                    className={!category ? 'chip active' : 'chip'}
                    onClick={() => selectCategory('')}
                  >
                    {lang === 'en' ? 'All' : '全部'}
                  </button>
                  {meta?.categories.map((item) => (
                    <button
                      key={item.name}
                      type="button"
                      className={category === item.name ? 'chip active' : 'chip'}
                      onClick={() => selectCategory(item.name)}
                    >
                      {translateCategory(item.name, lang)}
                      <small>{item.count}</small>
                    </button>
                  ))}
                </div>

                {category && visibleSubCategories.length > 0 && (
                  <div className="subcat-bar">
                    <span className="subcat-label">
                      {lang === 'en'
                        ? `${translateCategory(category, 'en')}:`
                        : `${category}细分：`}
                    </span>
                    <div className="chips">
                      <button
                        type="button"
                        className={!subCategory ? 'chip sub active' : 'chip sub'}
                        onClick={selectFilter(setSubCategory, '')}
                      >
                        {lang === 'en' ? 'All' : '全部'}
                      </button>
                      {visibleSubCategories.map((sub) => (
                        <button
                          key={sub.name}
                          type="button"
                          className={subCategory === sub.name ? 'chip sub active' : 'chip sub'}
                          onClick={selectFilter(setSubCategory, sub.name)}
                        >
                          {translateSubCategory(sub.name, lang)}
                          <small>{sub.count}</small>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              <div className="filter-group">
                <span className="filter-label">
                  {lang === 'en' ? 'Vehicle Type' : '适用车型'}
                </span>
                <div className="chips">
                  <button
                    type="button"
                    className={!vehicle ? 'chip active' : 'chip'}
                    onClick={selectFilter(setVehicle, '')}
                  >
                    {lang === 'en' ? 'All' : '全部'}
                  </button>
                  {meta?.vehicles.map((item) => (
                    <button
                      key={item.name}
                      type="button"
                      className={vehicle === item.name ? 'chip active' : 'chip'}
                      onClick={selectFilter(setVehicle, item.name)}
                    >
                      {translateVehicle(item.name, lang)}
                      <small>{item.count}</small>
                    </button>
                  ))}
                </div>
              </div>

              <label className="filter-group narrow">
                <span className="filter-label">
                  {lang === 'en' ? 'Load Capacity' : '额定载重'}
                </span>
                <select value={capacity} onChange={onSelectChange(setCapacity)}>
                  <option value="">{lang === 'en' ? 'Any' : '不限'}</option>
                  {meta?.capacities.map((item) => (
                    <option key={item.name} value={item.name}>
                      {translateCapacity(item.name, lang)} ({item.count})
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </section>

          <div className="result-bar">
            <div className="result-bar-left">
              <span>
                {lang === 'en' ? (
                  <>
                    Showing <strong>{result.total}</strong> products
                  </>
                ) : (
                  <>
                    当前显示 <strong>{result.total}</strong> 件商品
                  </>
                )}
              </span>
              {category && (
                <button
                  type="button"
                  className="active-filter-pill"
                  onClick={() => selectCategory('')}
                >
                  {lang === 'en' ? 'Category: ' : '分类：'}
                  {translateCategory(category, lang)} ×
                </button>
              )}
              {subCategory && (
                <button
                  type="button"
                  className="active-filter-pill"
                  onClick={() => {
                    setSubCategory('')
                    setPage(1)
                  }}
                >
                  {translateSubCategory(subCategory, lang)} ×
                </button>
              )}
              {vehicle && (
                <button
                  type="button"
                  className="active-filter-pill"
                  onClick={() => {
                    setVehicle('')
                    setPage(1)
                  }}
                >
                  {lang === 'en' ? 'Vehicle: ' : '车型：'}
                  {translateVehicle(vehicle, lang)} ×
                </button>
              )}
              {capacity && (
                <button
                  type="button"
                  className="active-filter-pill"
                  onClick={() => {
                    setCapacity('')
                    setPage(1)
                  }}
                >
                  {lang === 'en' ? 'Capacity: ' : '载重：'}
                  {translateCapacity(capacity, lang)} ×
                </button>
              )}
              {cleanedOnly && (
                <button
                  type="button"
                  className="active-filter-pill"
                  onClick={() => {
                    setCleanedOnly(false)
                    setPage(1)
                  }}
                >
                  {lang === 'en' ? 'Cleaned Titles Only' : '仅看已清洗标题'} ×
                </button>
              )}
              {keyword && (
                <button
                  type="button"
                  className="active-filter-pill"
                  onClick={() => {
                    setSearchInput('')
                    setKeyword('')
                    setPage(1)
                  }}
                >
                  {lang === 'en' ? 'Search: ' : '搜索：'}
                  {keyword} ×
                </button>
              )}
            </div>
            <div className="result-bar-actions">
              {(category || subCategory || vehicle || capacity || searchInput || keyword || governedOnly || cleanedOnly) && (
                <button
                  type="button"
                  className="clear-button"
                  onClick={() => {
                    setSearchInput('')
                    setKeyword('')
                    setCategory('')
                    setSubCategory('')
                    setVehicle('')
                    setCapacity('')
                    setGovernedOnly(false)
                    setCleanedOnly(false)
                    setPage(1)
                  }}
                >
                  {lang === 'en' ? 'Clear all' : '重置全部筛选'}
                </button>
              )}
              {basket.length > 0 && (
                <button
                  type="button"
                  className="result-basket-link"
                  onClick={() => setBasketOpen(true)}
                >
                  {lang === 'en'
                    ? `${basket.length} item(s) (${totalBasketQty} pcs) in Quote List →`
                    : `询价单已选 ${basket.length} 款（共 ${totalBasketQty} 件）→`}
                </button>
              )}
            </div>
          </div>

          {error && <p className="error-banner">{error}</p>}

          {loading ? (
            <div className="status-block">
              {lang === 'en' ? 'Loading products…' : '正在加载商品…'}
            </div>
          ) : result.items.length === 0 ? (
            <FindMoreFallback
              keyword={keyword || searchInput}
              findMore={result.findMore}
              lang={lang}
              onSelectSku={(sku) => setSelectedSku(sku)}
              onAddToBasket={addToBasket}
              onResetFilters={() => {
                setSearchInput('')
                setKeyword('')
                setCategory('')
                setSubCategory('')
                setVehicle('')
                setCapacity('')
                setGovernedOnly(false)
                setCleanedOnly(false)
                setPage(1)
              }}
            />
          ) : (
            <section
              className="product-grid"
              aria-label={lang === 'en' ? 'Product Catalog' : '商品列表'}
            >
              {result.items.map((product) => {
                const inBasket = basketSkus.has(product.sku)
                const specParts = []
                if (product.subCategory) {
                  specParts.push(translateSubCategory(product.subCategory, lang))
                }
                if (product.capacity) {
                  specParts.push(
                    lang === 'en'
                      ? translateCapacity(product.capacity, 'en')
                      : `载重 ${product.capacity}`,
                  )
                }
                if (product.vehicles?.length > 0) {
                  specParts.push(
                    product.vehicles
                      .slice(0, 2)
                      .map((v) => translateVehicle(v, lang))
                      .join(' / '),
                  )
                }

                const displayTitle = getDisplayProductName(product, lang)
                return (
                  <article key={product.sku} className="product-card">
                    <button
                      type="button"
                      className="card-image-button"
                      onClick={() => setSelectedSku(product.sku)}
                      aria-label={
                        lang === 'en'
                          ? `View ${product.sku}`
                          : `查看 ${product.sku} 详情`
                      }
                    >
                      <ImageWithFallback src={product.images[0]} alt={displayTitle} lang={lang} />
                    </button>
                    <div className="card-body">
                      <div className="card-meta">
                        <span className="sku">{product.sku}</span>
                        <span className="meta-sep" aria-hidden="true">·</span>
                        <span className="group">{translateCategory(product.group, lang)}</span>
                      </div>
                      <h2 title={displayTitle}>
                        <button
                          type="button"
                          className="card-title-btn"
                          onClick={() => setSelectedSku(product.sku)}
                        >
                          {displayTitle}
                        </button>
                      </h2>
                      {specParts.length > 0 && (
                        <p className="card-spec-line">
                          {specParts.join(' · ')}
                        </p>
                      )}
                      <div className="card-foot">
                        <strong>{formatPriceByLang(product.price, lang)}</strong>
                        <div className="card-foot-actions">
                          <button
                            type="button"
                            className={inBasket ? 'card-basket-btn added' : 'card-basket-btn'}
                            onClick={() => addToBasket(product)}
                          >
                            {inBasket
                              ? lang === 'en'
                                ? '✓ Added'
                                : '✓ 已加询价'
                              : lang === 'en'
                                ? 'Request Quote'
                                : '加入询价'}
                          </button>
                          <button
                            type="button"
                            className="card-detail-btn"
                            onClick={() => setSelectedSku(product.sku)}
                          >
                            {lang === 'en' ? 'Details' : '详情'}
                          </button>
                        </div>
                      </div>
                    </div>
                  </article>
                )
              })}
            </section>
          )}

          {pages > 1 && (
            <nav className="pagination" aria-label={lang === 'en' ? 'Pagination' : '分页'}>
              <button type="button" disabled={page <= 1} onClick={() => setPage(page - 1)}>
                {lang === 'en' ? '← Previous' : '上一页'}
              </button>
              <span>{page} / {pages}</span>
              <button type="button" disabled={page >= pages} onClick={() => setPage(page + 1)}>
                {lang === 'en' ? 'Next →' : '下一页'}
              </button>
            </nav>
          )}

          <div id="ask-section">
            <div className="visual-lookup-entry">
              <button
                type="button"
                className="swiss-btn-secondary"
                onClick={() => setVisualLookupOpen(true)}
              >
                {lang === 'en' ? '📷 Photo / Spec Lookup' : '📷 拍照/按尺寸找件'}
              </button>
              <span className="visual-lookup-entry-hint">
                {lang === 'en'
                  ? 'Upload an old part photo or enter measured size & voltage — we match 460 in-stock SKUs.'
                  : '上传旧件/铭牌照片，或输入实测尺寸与电压 — 自动匹配 460 条在售货号。'}
              </span>
            </div>
            <AskAssistant
              mode="global"
              lang={lang}
              activeCategory={category}
              activeVehicle={vehicle}
              onSelectSku={(sku) => setSelectedSku(sku)}
              onAddToBasket={addToBasket}
            />
          </div>

          <AboutContactSection
            lang={lang}
            meta={meta}
            onOpenBasket={() => setBasketOpen(true)}
          />

          {/* Collapsible Site-Owner Data & Export Tools (kept out of normal buyer view) */}
          <details className="admin-tools-accordion" id="governance-section">
            <summary>
              {lang === 'en'
                ? 'Catalog Data Governance & WordPress Export Tools (For Site Admin)'
                : '站长工具：464 条商品分类治理明细与 WordPress 同步脚本导出'}
            </summary>
            <div className="admin-tools-body">
              <CategoryGovernancePanel
                governance={meta?.governance}
                lang={lang}
                governedOnly={governedOnly}
                onToggleGovernedOnly={() => {
                  setGovernedOnly((prev) => !prev)
                  setPage(1)
                }}
                cleanedOnly={cleanedOnly}
                onToggleCleanedOnly={() => {
                  setCleanedOnly((prev) => !prev)
                  setPage(1)
                }}
                onSelectCategory={selectCategory}
                onSelectSku={(sku) => setSelectedSku(sku)}
              />
              <LaunchReadinessCenter lang={lang} />
            </div>
          </details>
        </main>
      </div>

      {/* Deep Royal Blue Corporate Footer with Repaired Pure White ATS Logo — matching 13_页脚白色logo_首页长图.png */}
      <footer className="site-footer-band">
        <div className="site-footer-inner">
          <div className="footer-grid">
            <div className="footer-brand-col">
              <AtsLogo variant="white" height={40} />
              <p className="footer-desc">
                {lang === 'en'
                  ? 'Replacement parts and handling equipment for forklifts, pallet trucks and warehouse vehicles. Quotes on request.'
                  : '供应叉车、托盘搬运车及仓储车辆替换配件与整机搬运设备。支持按件号或旧件照片核对报价。'}
              </p>
              <ul className="footer-contact-list">
                <li>Wuhan, Hubei, P.R.China</li>
                <li>
                  WhatsApp:{' '}
                  <a
                    href={`https://wa.me/${OFFICIAL_CONTACT.whatsappNumber}`}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    {OFFICIAL_CONTACT.whatsappDisplay}
                  </a>
                </li>
                <li>
                  Email:{' '}
                  <a href={`mailto:${OFFICIAL_CONTACT.email}`}>{OFFICIAL_CONTACT.email}</a>
                </li>
              </ul>
            </div>

            <div className="footer-links-col">
              <h4>{lang === 'en' ? 'USEFUL LINKS' : '常用导航'}</h4>
              <ul>
                <li>
                  <button type="button" onClick={() => selectCategory('')}>
                    {lang === 'en' ? 'Shop All Parts' : '全部在售商品'}
                  </button>
                </li>
                <li>
                  <button type="button" onClick={() => selectCategory('车身')}>
                    {lang === 'en' ? 'Body & Frame Parts' : '车身及车架配件'}
                  </button>
                </li>
                <li>
                  <button type="button" onClick={() => selectCategory('轮系')}>
                    {lang === 'en' ? 'Wheels & Castors' : '车轮与脚轮'}
                  </button>
                </li>
                <li>
                  <button type="button" onClick={() => selectCategory('手柄')}>
                    {lang === 'en' ? 'Handles & Controls' : '手柄与操纵件'}
                  </button>
                </li>
                <li>
                  <button type="button" onClick={() => selectCategory('电气与电池')}>
                    {lang === 'en' ? 'Electrical & Batteries' : '电气与电池'}
                  </button>
                </li>
                <li>
                  <a href="#about-contact">
                    {lang === 'en' ? 'Contact Us' : '联系我们'}
                  </a>
                </li>
              </ul>
            </div>
          </div>

          <div className="footer-bottom-bar">
            <span>
              © 2026 <strong>{OFFICIAL_CONTACT.companyEn}</strong>. {lang === 'en' ? 'All rights reserved.' : '保留所有权利。'}
            </span>
            <span className="footer-meta-stats">
              {OFFICIAL_CONTACT.email} &nbsp;|&nbsp; WhatsApp {OFFICIAL_CONTACT.whatsappDisplay}
            </span>
          </div>
        </div>
      </footer>

      <DetailDrawer
        sku={selectedSku}
        lang={lang}
        onClose={() => setSelectedSku('')}
        onSelectSku={(nextSku) => setSelectedSku(nextSku)}
        onAddToBasket={addToBasket}
        basketSkus={basketSkus}
        staticProducts={staticProducts}
      />

      <VisualPartLookupModal
        open={visualLookupOpen}
        lang={lang}
        categories={meta?.categories?.map((c) => c.name) || []}
        basketSkus={basketSkus}
        catalogProducts={staticProducts}
        onClose={() => setVisualLookupOpen(false)}
        onSelectSku={(sku) => setSelectedSku(sku)}
        onAddToBasket={addToBasket}
      />

      <BatchSkuLookupModal
        open={batchLookupOpen}
        lang={lang}
        catalogProducts={staticProducts}
        onClose={() => setBatchLookupOpen(false)}
        onAddBatchToBasket={addBatchToBasket}
        onInspectSku={(sku) => {
          setBatchLookupOpen(false)
          setSelectedSku(sku)
        }}
      />

      <InquiryBasketDrawer
        open={basketOpen}
        items={basket}
        lang={lang}
        quoteMeta={quoteMeta}
        onUpdateQuoteMeta={(patch) => setQuoteMeta((prev) => ({ ...prev, ...patch }))}
        buyerNote={basketNote}
        onChangeBuyerNote={setBasketNote}
        onClose={() => setBasketOpen(false)}
        onUpdateQty={updateBasketQty}
        onRemoveItem={removeBasketItem}
        onClearBasket={clearBasket}
        onInspectSku={(sku) => {
          setBasketOpen(false)
          setSelectedSku(sku)
        }}
      />

      <SpecCompareDrawer
        open={compareOpen}
        items={basket}
        catalog={staticProducts}
        lang={lang}
        onClose={() => setCompareOpen(false)}
      />

      <PrintQuoteSheet
        items={basket}
        quoteMeta={quoteMeta}
        buyerNote={basketNote}
        lang={lang}
      />
    </div>
  )
}
