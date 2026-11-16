import { useCallback, useEffect, useMemo, useRef, useState } from 'react'

const PAGE_SIZE = 24

function money(value) {
  const amount = Number(value) || 0
  if (amount <= 0) return '价格待确认'
  // 不写装饰性零尾：420 显示 $420，98.58 显示 $98.58
  return `$${Number(amount.toFixed(2))}`
}

function ImageWithFallback({ src, alt }) {
  const [failed, setFailed] = useState(false)
  useEffect(() => setFailed(false), [src])
  if (!src || failed) {
    return (
      <div className="image-fallback" role="img" aria-label={alt}>
        <span>暂无图片</span>
      </div>
    )
  }
  return (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      onError={() => setFailed(true)}
    />
  )
}

const OFFICIAL_EMAIL = 'maxtan@atstrading.cn'
const OFFICIAL_WHATSAPP = '8615282651307'

function inquiryText(product) {
  return [
    'Hello,',
    '',
    'I would like to get a quotation for the following item:',
    '',
    `Item number: ${product.sku}`,
    `Description: ${product.name}`,
    '',
    'Could you please advise the FOB price, MOQ and lead time?',
    '',
    'Best regards,',
  ].join('\n')
}

function InquiryPanel({ product, onClose }) {
  const [copied, setCopied] = useState(false)
  const text = inquiryText(product)
  const whatsappUrl = `https://wa.me/${OFFICIAL_WHATSAPP}?text=${encodeURIComponent(text)}`
  const mailtoUrl = `mailto:${OFFICIAL_EMAIL}?subject=${encodeURIComponent(`${product.sku} 询价`)}&body=${encodeURIComponent(text)}`

  async function copyText() {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      // 剪贴板不可用（非 https / 老浏览器）时退回手动复制框
      window.prompt('Copy the enquiry text below:', text)
    }
  }

  return (
    <section className="inquiry-panel" aria-label="Request a quotation">
      <div className="inquiry-head">
        <h4>Request a quotation</h4>
        <button type="button" className="close-button" onClick={onClose} aria-label="close">×</button>
      </div>
      <p className="inquiry-item">{product.sku} · {product.name}</p>
      <pre className="inquiry-text">{text}</pre>
      <div className="inquiry-actions">
        <button type="button" className="inquiry-copy" onClick={copyText}>{copied ? 'Copied' : 'Copy text'}</button>
        <a className="inquiry-wa" href={whatsappUrl} target="_blank" rel="noreferrer">Send via WhatsApp</a>
        <a className="inquiry-mail" href={mailtoUrl}>Send via Email</a>
      </div>
      <p className="inquiry-note">Prices, MOQ and lead times are confirmed manually by our team. No terms are implied by this enquiry.</p>
    </section>
  )
}

function AskPanel({ product, onPickSku }) {
  const [question, setQuestion] = useState('')
  const [asking, setAsking] = useState(false)
  const [answer, setAnswer] = useState(null)
  const [error, setError] = useState('')

  async function ask() {
    const text = question.trim()
    if (!text || asking) return
    setAsking(true)
    setError('')
    setAnswer(null)
    try {
      const response = await fetch('/api/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: text, sku: product.sku }),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data?.error || `请求失败（HTTP ${response.status}）`)
      setAnswer(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setAsking(false)
    }
  }

  return (
    <section className="ask-panel" aria-label="Ask about this part">
      <h4>问这个件 · Ask about this part</h4>
      <div className="ask-row">
        <input
          type="text"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={(event) => { if (event.key === 'Enter') ask() }}
          placeholder="e.g. Which filter fits a forklift? 例：适合叉车的滤芯有哪些？"
          maxLength={500}
        />
        <button type="button" className="ask-send" onClick={ask} disabled={asking || !question.trim()}>
          {asking ? '…' : '提问'}
        </button>
      </div>
      {error && <p className="error-banner">{error}</p>}
      {answer && (
        <div className="ask-answer">
          <p className="preserve-lines">{answer.reply}</p>
          {answer.fallback && <p className="ask-fallback-note">（AI 服务暂不可用，以上为按关键词从商品数据里直接筛出的结果）</p>}
          {answer.candidates?.length > 0 && (
            <div className="ask-chips">
              {answer.candidates.map((item) => (
                <button
                  key={item.sku}
                  type="button"
                  className={item.sku === product.sku ? 'ask-chip current' : 'ask-chip'}
                  onClick={() => item.sku !== product.sku && onPickSku(item.sku)}
                >
                  {item.sku}
                </button>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  )
}

function DetailDrawer({ sku, onClose, onPickSku }) {
  const [detail, setDetail] = useState(null)
  const [error, setError] = useState('')
  const [inquiryOpen, setInquiryOpen] = useState(false)

  useEffect(() => {
    if (!sku) return
    let cancelled = false
    setDetail(null)
    setError('')
    setInquiryOpen(false)
    fetch(`/api/products/${encodeURIComponent(sku)}`)
      .then((response) => {
        if (!response.ok) throw new Error('读取商品详情失败')
        return response.json()
      })
      .then((data) => {
        if (!cancelled) setDetail(data)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
    return () => { cancelled = true }
  }, [sku])

  useEffect(() => {
    if (!sku) return
    const onKey = (event) => { if (event.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [sku, onClose])

  if (!sku) return null

  return (
    <div className="drawer-backdrop" onMouseDown={onClose}>
      <aside className="drawer" onMouseDown={(event) => event.stopPropagation()} aria-label="商品详情">
        <div className="drawer-head">
          <div>
            <span className="eyebrow">商品详情</span>
            <h2>{detail?.sku || sku}</h2>
          </div>
          <button type="button" className="close-button" onClick={onClose} aria-label="关闭详情">×</button>
        </div>
        {error && <p className="error-banner">{error}</p>}
        {!detail && !error && <p className="muted">正在读取商品数据…</p>}
        {detail && (
          <div className="drawer-body">
            <ImageWithFallback src={detail.images[0]} alt={detail.name} />
            <h3>{detail.name}</h3>
            <div className="detail-price">{money(detail.price)}</div>
            <dl className="detail-grid">
              <div><dt>分类</dt><dd>{detail.categories || '未分类'}</dd></div>
              <div><dt>载重</dt><dd>{detail.capacity || '未提供'}</dd></div>
              <div><dt>材质</dt><dd>{detail.material || '未提供'}</dd></div>
              <div><dt>原生车型字段</dt><dd>{detail.vehicleModel || '未提供'}</dd></div>
              <div><dt>标题识别车型</dt><dd>{detail.vehicles.length ? detail.vehicles.join('、') : '未识别'}</dd></div>
              <div><dt>库存</dt><dd>{detail.inStock ? '有货' : '未提供'}</dd></div>
            </dl>
            {detail.shortDescription && (
              <section className="detail-section">
                <h4>简介</h4>
                <p>{detail.shortDescription}</p>
              </section>
            )}
            {detail.description && (
              <section className="detail-section">
                <h4>详细描述</h4>
                <p className="preserve-lines">{detail.description}</p>
              </section>
            )}
            <p className="detail-note">
              本页只展示 CSV 中已有的信息。适配性、价格和交期请以人工询价回复为准。
            </p>
            {!inquiryOpen && (
              <button type="button" className="inquiry-open" onClick={() => setInquiryOpen(true)}>
                询价这件
              </button>
            )}
            {inquiryOpen && <InquiryPanel product={detail} onClose={() => setInquiryOpen(false)} />}
            <AskPanel product={detail} onPickSku={onPickSku} />
          </div>
        )}
      </aside>
    </div>
  )
}

export default function App() {
  // 初始状态从网址恢复：分享 ?q=..&sku=.. 链接、刷新、前进后退都不丢筛选
  const initial = useMemo(() => {
    const params = new URLSearchParams(window.location.search)
    return {
      keyword: params.get('q') || '',
      category: params.get('category') || '',
      vehicle: params.get('vehicle') || '',
      capacity: params.get('capacity') || '',
      sort: params.get('sort') || 'relevance',
      page: Math.max(1, Number(params.get('page')) || 1),
      sku: params.get('sku') || '',
    }
  }, [])

  const [meta, setMeta] = useState(null)
  const [keyword, setKeyword] = useState(initial.keyword)
  const [category, setCategory] = useState(initial.category)
  const [vehicle, setVehicle] = useState(initial.vehicle)
  const [capacity, setCapacity] = useState(initial.capacity)
  const [sort, setSort] = useState(initial.sort)
  const [page, setPage] = useState(initial.page)
  const [result, setResult] = useState({ total: 0, items: [] })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selectedSku, setSelectedSku] = useState(initial.sku)
  const searchTimer = useRef(null)

  useEffect(() => {
    fetch('/api/meta')
      .then((response) => response.json())
      .then(setMeta)
      .catch(() => setError('无法读取商品元信息，请检查服务是否启动'))
  }, [])

  useEffect(() => {
    const params = new URLSearchParams({ page: String(page), pageSize: String(PAGE_SIZE), sort })
    if (keyword.trim()) params.set('q', keyword.trim())
    if (category) params.set('category', category)
    if (vehicle) params.set('vehicle', vehicle)
    if (capacity) params.set('capacity', capacity)

    let cancelled = false
    setLoading(true)
    setError('')
    fetch(`/api/products?${params}`)
      .then((response) => {
        if (!response.ok) throw new Error('读取商品列表失败')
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
    return () => { cancelled = true }
  }, [keyword, category, vehicle, capacity, sort, page])

  // 状态变了就写回浏览器网址（replaceState 不堆历史），供分享与刷新恢复
  useEffect(() => {
    const params = new URLSearchParams()
    if (keyword.trim()) params.set('q', keyword.trim())
    if (category) params.set('category', category)
    if (vehicle) params.set('vehicle', vehicle)
    if (capacity) params.set('capacity', capacity)
    if (sort !== 'relevance') params.set('sort', sort)
    if (page > 1) params.set('page', String(page))
    if (selectedSku) params.set('sku', selectedSku)
    const query = params.toString()
    window.history.replaceState(null, '', query ? `?${query}` : window.location.pathname)
  }, [keyword, category, vehicle, capacity, sort, page, selectedSku])

  // 浏览器前进/后退时按网址恢复筛选与详情
  useEffect(() => {
    const onPop = () => {
      const params = new URLSearchParams(window.location.search)
      setKeyword(params.get('q') || '')
      setCategory(params.get('category') || '')
      setVehicle(params.get('vehicle') || '')
      setCapacity(params.get('capacity') || '')
      setSort(params.get('sort') || 'relevance')
      setPage(Math.max(1, Number(params.get('page')) || 1))
      setSelectedSku(params.get('sku') || '')
    }
    window.addEventListener('popstate', onPop)
    return () => window.removeEventListener('popstate', onPop)
  }, [])

  const resetPage = useCallback((setter) => (value) => {
    setter(value)
    setPage(1)
  }, [])

  const onKeywordChange = (event) => {
    const value = event.target.value
    setKeyword(value)
    setPage(1)
    clearTimeout(searchTimer.current)
    searchTimer.current = setTimeout(() => setKeyword(value.trim()), 250)
  }

  const pages = useMemo(
    () => Math.max(1, Math.ceil(result.total / PAGE_SIZE)),
    [result.total],
  )

  const activeFilters = [category, vehicle, capacity].filter(Boolean).length

  return (
    <div className="app-shell">
      <header className="site-header">
        <div className="brand">
          <div className="brand-mark">ATS</div>
          <div>
            <strong>配件查询助手</strong>
            <span>ATS INTERNATIONAL TRADING · 原型演示</span>
          </div>
        </div>
        <span className="prototype-badge">原型 · 阶段二</span>
      </header>

      <main>
        <section className="intro">
          <h1>查找配件，先看数据</h1>
          <p>
            这里只展示商品 CSV 里已有的信息，共 <strong>{meta?.total ?? '464'}</strong> 条。
            可按货号、名称、描述关键词搜索，也可以按分类、载重筛选。
          </p>
        </section>

        <section className="filter-panel" aria-label="商品筛选">
          <div className="search-row">
            <label className="search-box">
              <span className="sr-only">搜索商品</span>
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 4a6 6 0 104.47 10.03l4.25 4.25 1.41-1.41-4.25-4.25A6 6 0 0010 4zm0 2a4 4 0 110 8 4 4 0 010-8z" /></svg>
              <input
                type="search"
                value={keyword}
                onChange={onKeywordChange}
                placeholder="搜索货号、名称、描述、车型关键词…"
              />
            </label>
            <label className="select-box">
              <span>排序</span>
              <select value={sort} onChange={(event) => resetPage(setSort)(event.target.value)}>
                <option value="relevance">默认顺序</option>
                <option value="priceAsc">价格从低到高</option>
                <option value="priceDesc">价格从高到低</option>
                <option value="sku">按货号</option>
              </select>
            </label>
          </div>

          <div className="filter-row">
            <div className="filter-group">
              <span className="filter-label">商品分类</span>
              <div className="chips">
                <button type="button" className={!category ? 'chip active' : 'chip'} onClick={() => resetPage(setCategory)('')}>全部</button>
                {meta?.categories.map((item) => (
                  <button
                    key={item.name}
                    type="button"
                    className={category === item.name ? 'chip active' : 'chip'}
                    onClick={() => resetPage(setCategory)(item.name)}
                  >
                    {item.name}<small>{item.count}</small>
                  </button>
                ))}
              </div>
            </div>
            <div className="filter-group">
              <span className="filter-label">标题识别车型 <em>非原生字段</em></span>
              <div className="chips">
                <button type="button" className={!vehicle ? 'chip active' : 'chip'} onClick={() => resetPage(setVehicle)('')}>不限</button>
                {meta?.vehicles.map((item) => (
                  <button
                    key={item.name}
                    type="button"
                    className={vehicle === item.name ? 'chip active' : 'chip'}
                    onClick={() => resetPage(setVehicle)(item.name)}
                  >
                    {item.name}<small>{item.count}</small>
                  </button>
                ))}
              </div>
            </div>
            <label className="filter-group narrow">
              <span className="filter-label">载重</span>
              <select value={capacity} onChange={(event) => resetPage(setCapacity)(event.target.value)}>
                <option value="">不限</option>
                {meta?.capacities.map((item) => (
                  <option key={item.name} value={item.name}>{item.name}（{item.count}）</option>
                ))}
              </select>
            </label>
          </div>
        </section>

        <div className="result-bar">
          <span>
            找到 <strong>{result.total}</strong> 件商品
            {activeFilters > 0 && ` · 已选 ${activeFilters} 项筛选`}
          </span>
          {(category || vehicle || capacity || keyword) && (
            <button
              type="button"
              className="clear-button"
              onClick={() => {
                setKeyword('')
                setCategory('')
                setVehicle('')
                setCapacity('')
                setPage(1)
              }}
            >
              清除筛选
            </button>
          )}
        </div>

        {error && <p className="error-banner">{error}</p>}

        {loading ? (
          <div className="status-block">正在读取商品数据…</div>
        ) : result.items.length === 0 ? (
          <div className="status-block">没有符合条件的商品，换个关键词或放宽筛选试试。</div>
        ) : (
          <section className="product-grid" aria-label="商品列表">
            {result.items.map((product) => (
              <article key={product.sku} className="product-card">
                <button type="button" className="card-image-button" onClick={() => setSelectedSku(product.sku)} aria-label={`查看 ${product.sku} 详情`}>
                  <ImageWithFallback src={product.images[0]} alt={product.name} />
                </button>
                <div className="card-body">
                  <div className="card-meta">
                    <span className="sku">{product.sku}</span>
                    <span className="group">{product.group}</span>
                  </div>
                  <h2 title={product.name}>{product.name}</h2>
                  <div className="card-tags">
                    {product.capacity && <span>载重 {product.capacity}</span>}
                    {product.vehicles.slice(0, 2).map((item) => <span key={item}>{item}</span>)}
                  </div>
                  <div className="card-foot">
                    <strong>{money(product.price)}</strong>
                    <button type="button" onClick={() => setSelectedSku(product.sku)}>查看详情</button>
                  </div>
                </div>
              </article>
            ))}
          </section>
        )}

        {pages > 1 && (
          <nav className="pagination" aria-label="分页">
            <button type="button" disabled={page <= 1} onClick={() => setPage(page - 1)}>上一页</button>
            <span>{page} / {pages}</span>
            <button type="button" disabled={page >= pages} onClick={() => setPage(page + 1)}>下一页</button>
          </nav>
        )}
      </main>

      <footer className="site-footer">
        <p>
          数据源：全店商品_统一导入_464条_20261109.csv。本原型不连接主站数据库、不做交易与支付，
          适配性与报价以人工回复为准。
        </p>
        {meta && (
          <p className="muted">
            原生车型字段有值的商品：{meta.source.nativeVehicleFieldFilled} / {meta.total}；
            有零售价的商品：{meta.source.priced} / {meta.total}。
          </p>
        )}
      </footer>

      <DetailDrawer sku={selectedSku} onClose={() => setSelectedSku('')} onPickSku={setSelectedSku} />
    </div>
  )
}
