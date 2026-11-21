import { useEffect, useMemo, useRef, useState } from 'react'
import {
  OFFICIAL_CONTACT,
  formatPriceByLang,
  translateCategory,
  translateVehicle,
} from '../config/siteConfig.js'
import { getDisplayProductName } from '../config/quoteExport.js'
import { matchProductsBySpecs } from '../config/specLookup.js'
import {
  COMMON_WHEEL_DIMENSIONS,
  STANDARD_VOLTAGES,
  buildPhotoSourcingLinks,
} from '../config/specLookup.js'

const MAX_UPLOAD_EDGE = 1024

function compressImageToDataUrl(file, isEn = false) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onerror = () => reject(new Error(isEn ? 'Failed to read selected photo.' : '读取图片失败'))
    reader.onload = () => {
      const img = new Image()
      img.onerror = () => reject(new Error(isEn ? 'Unsupported or corrupted image file.' : '无法解析所选图片格式'))
      img.onload = () => {
        const scale = Math.min(1, MAX_UPLOAD_EDGE / Math.max(img.width || 1, img.height || 1))
        const targetW = Math.max(1, Math.round((img.width || 1) * scale))
        const targetH = Math.max(1, Math.round((img.height || 1) * scale))
        const canvas = document.createElement('canvas')
        canvas.width = targetW
        canvas.height = targetH
        const ctx = canvas.getContext('2d')
        if (!ctx) {
          resolve({
            dataUrl: String(reader.result || ''),
            mimeType: file.type || 'image/jpeg',
            width: img.width,
            height: img.height,
          })
          return
        }
        ctx.fillStyle = '#ffffff'
        ctx.fillRect(0, 0, targetW, targetH)
        ctx.drawImage(img, 0, 0, targetW, targetH)
        const jpegUrl = canvas.toDataURL('image/jpeg', 0.84)
        resolve({
          dataUrl: jpegUrl,
          mimeType: 'image/jpeg',
          width: targetW,
          height: targetH,
        })
      }
      img.src = String(reader.result || '')
    }
    reader.readAsDataURL(file)
  })
}

export default function VisualPartLookupModal({
  open,
  lang = 'zh',
  catalogTransLang = '',
  categories = [],
  basketSkus = new Set(),
  compareSkus = [],
  catalogProducts = [], // 静态模式：全量 464 商品数组（缺省则走 /api 端点）
  onClose,
  onSelectSku,
  onAddToBasket,
  onToggleCompare,
}) {
  const isEn = lang === 'en'
  const fileInputRef = useRef(null)

  const [photoPreview, setPhotoPreview] = useState('')
  const [photoMime, setPhotoMime] = useState('image/jpeg')
  const [photoName, setPhotoName] = useState('')
  const [dimension, setDimension] = useState('')
  const [voltage, setVoltage] = useState('')
  const [category, setCategory] = useState('')
  const [notes, setNotes] = useState('')
  const [dragOver, setDragOver] = useState(false)
  const [loadingMode, setLoadingMode] = useState('') // '' | 'ai' | 'spec'
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  useEffect(() => {
    if (!open) return
    const onKey = (event) => {
      if (event.key === 'Escape') onClose?.()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onClose])

  const manualLinks = useMemo(
    () =>
      buildPhotoSourcingLinks({
        dimension: dimension.trim(),
        voltage,
        category: result?.analysis?.atsCategory || category,
        notes: notes.trim(),
        detectedCodes: result?.analysis?.detectedCodes || [],
        detectedPartType: result?.analysis?.partType || '',
        lang,
      }),
    [dimension, voltage, category, notes, result, lang],
  )

  if (!open) return null

  const handleFilePicked = async (file) => {
    if (!file) return
    if (!/^image\/(jpeg|png|webp)$/i.test(file.type)) {
      setError(
        isEn
          ? 'Please select a JPG, PNG, or WebP photo.'
          : '请上传 JPG、PNG 或 WebP 格式的旧件或铭牌照片。',
      )
      return
    }
    if (file.size > 12 * 1024 * 1024) {
      setError(isEn ? 'Photo must be under 12 MB.' : '图片体积请控制在 12MB 以内。')
      return
    }
    setError('')
    try {
      const processed = await compressImageToDataUrl(file, isEn)
      setPhotoPreview(processed.dataUrl)
      setPhotoMime(processed.mimeType)
      setPhotoName(file.name)
    } catch (err) {
      setError(err.message || (isEn ? 'Unable to read photo.' : '无法读取该照片，请换一张重试。'))
    }
  }

  const handleDrop = (event) => {
    event.preventDefault()
    setDragOver(false)
    const file = event.dataTransfer?.files?.[0]
    if (file) handleFilePicked(file)
  }

  const handleIdentifyPhoto = async () => {
    if (!photoPreview) {
      setError(
        isEn
          ? 'Upload a photo first, or use "Match by Size & Voltage" directly below.'
          : '请先上传一张旧件或整车铭牌照片，或直接点击下方「按尺寸/电压直查目录」。',
      )
      return
    }
    setLoadingMode('ai')
    setError('')
    try {
      // 静态模式：/api/identify-part 不可用（无 Node 服务），引导走尺寸直查/人工通道
      if (Array.isArray(catalogProducts) && catalogProducts.length > 0) {
        throw new Error(
          isEn
            ? 'AI photo identification is unavailable in this deployment. Use "Match by Size & Voltage" below, or send the photo via WhatsApp / Email.'
            : '当前部署暂不支持 AI 识图，请使用下方「按尺寸/电压直查目录」，或把照片直接通过 WhatsApp / 邮箱发给客服核型。',
        )
      }
      const base64Data = photoPreview.includes(',') ? photoPreview.split(',')[1] : photoPreview
      const response = await fetch('/api/identify-part', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          imageBase64: base64Data,
          mimeType: photoMime,
          dimension: dimension.trim(),
          voltage,
          category,
          notes: notes.trim(),
          lang,
        }),
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(
          data.error ||
            (isEn
              ? `Photo identification failed (HTTP ${response.status})`
              : `识图接口返回异常（HTTP ${response.status}）`),
        )
      }
      setResult(data)
    } catch (err) {
      setError(
        err.message ||
          (isEn
            ? 'AI photo identification is temporarily unavailable. You can still match by dimensions or send the photo directly via WhatsApp / Email.'
            : 'AI 识图暂时不可用，您仍可先按尺寸/电压直查目录，或直接把照片发给客服人工核型。'),
      )
    } finally {
      setLoadingMode('')
    }
  }

  const handleSpecDirectMatch = async () => {
    if (!dimension.trim() && !voltage && !category && !notes.trim()) {
      setError(
        isEn
          ? 'Enter at least one dimension (e.g. 100×51), voltage, category, or note.'
          : '请至少填写一项实测尺寸（如 100×51）、额定电压、配件系统或关键词。',
      )
      return
    }
    setLoadingMode('spec')
    setError('')
    try {
      // 静态模式（catalogProducts 非空）：直接用前端 matchProductsBySpecs 本地匹配，无 Node 服务
      if (Array.isArray(catalogProducts) && catalogProducts.length > 0) {
        const matched = matchProductsBySpecs(catalogProducts, {
          dimension: dimension.trim(),
          voltage,
          category,
          notes: notes.trim(),
          limit: 8,
          lang,
        })
        setResult({
          mode: 'spec',
          analysis: null,
          matches: matched.map((entry) => ({
            score: entry.score,
            matchReasons: entry.matchReasons,
            product: entry.product,
          })),
        })
        return
      }
      // API 模式：走 Node 服务端点
      const response = await fetch('/api/products/spec-match', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          dimension: dimension.trim(),
          voltage,
          category,
          notes: notes.trim(),
          limit: 8,
          lang,
        }),
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) {
        throw new Error(data.error || (isEn ? 'Spec lookup failed' : '规格筛选失败'))
      }
      setResult({
        mode: 'spec',
        analysis: null,
        matches: data.matches || [],
      })
    } catch (err) {
      setError(err.message || (isEn ? 'Lookup failed' : '规格查询失败'))
    } finally {
      setLoadingMode('')
    }
  }

  const clearAll = () => {
    setPhotoPreview('')
    setPhotoName('')
    setDimension('')
    setVoltage('')
    setCategory('')
    setNotes('')
    setError('')
    setResult(null)
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  const titleLang = catalogTransLang || lang
  const matches = Array.isArray(result?.matches) ? result.matches : []

  return (
    <div className="drawer-backdrop modal-backdrop" onMouseDown={onClose}>
      <section
        className="visual-lookup-modal"
        role="dialog"
        aria-modal="true"
        aria-label={isEn ? 'Photo & Caliper Spec Part Lookup' : '旧件拍照与卡尺规格找件'}
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="drawer-head">
          <div>
            <span className="eyebrow">
              {isEn
                ? 'AI PHOTO IDENTIFICATION · CALIPER & VOLTAGE MATCHING'
                : '旧件实拍 / 整车铭牌 AI 识图 · 实测尺寸与电压直筛'}
            </span>
            <h2>
              {isEn
                ? 'Identify Part by Photo or Measured Specs'
                : '旧件拍照识图 · 按实测尺寸与电压找件'}
            </h2>
          </div>
          <button
            type="button"
            className="close-button"
            onClick={onClose}
            aria-label={isEn ? 'Close photo and spec lookup' : '关闭识图找件窗口'}
          >
            ×
          </button>
        </div>

        <div className="visual-lookup-body">
          <div className="visual-lookup-grid">
            {/* Left column: photo upload + measured caliper specs */}
            <div className="visual-input-col">
              <div
                className={`visual-dropzone ${dragOver ? 'drag-over' : ''} ${photoPreview ? 'has-photo' : ''}`}
                onDragOver={(e) => {
                  e.preventDefault()
                  setDragOver(true)
                }}
                onDragLeave={() => setDragOver(false)}
                onDrop={handleDrop}
              >
                <input
                  ref={fileInputRef}
                  id="visual-part-photo-input"
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="sr-only"
                  onChange={(e) => handleFilePicked(e.target.files?.[0])}
                />

                {photoPreview ? (
                  <div className="visual-preview-box">
                    <img
                      src={photoPreview}
                      alt={photoName || (isEn ? 'Uploaded part photo' : '已上传旧件照片')}
                    />
                    <div className="visual-preview-bar">
                      <span title={photoName}>
                        {photoName || (isEn ? 'Photo ready' : '已载入照片')}
                      </span>
                      <div className="visual-preview-btns">
                        <button
                          type="button"
                          onClick={() => fileInputRef.current?.click()}
                        >
                          {isEn ? 'Replace' : '更换'}
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setPhotoPreview('')
                            setPhotoName('')
                            if (fileInputRef.current) fileInputRef.current.value = ''
                          }}
                        >
                          {isEn ? 'Remove' : '移除'}
                        </button>
                      </div>
                    </div>
                  </div>
                ) : (
                  <label htmlFor="visual-part-photo-input" className="visual-drop-label">
                    <svg viewBox="0 0 24 24" aria-hidden="true">
                      <path d="M9 3L7.17 5H4a2 2 0 00-2 2v12a2 2 0 002 2h16a2 2 0 002-2V7a2 2 0 00-2-2h-3.17L15 3H9zm3 14a5 5 0 110-10 5 5 0 010 10zm0-2a3 3 0 100-6 3 3 0 000 6z" />
                    </svg>
                    <strong>
                      {isEn
                        ? 'Upload Old Part or Truck Nameplate Photo'
                        : '点击或拖入旧件实拍图 / 整车铭牌照片'}
                    </strong>
                    <span>
                      {isEn
                        ? 'JPG / PNG / WebP · AI extracts visible markings, part type & matches our 464 SKUs'
                        : '支持 JPG / PNG / WebP · AI 自动读取铭牌字样、识别部件类别并匹配 464 件在售目录'}
                    </span>
                  </label>
                )}
              </div>

              <div className="visual-spec-form">
                <div className="visual-spec-row">
                  <label className="visual-field">
                    <span>{isEn ? 'Measured Size (mm, optional)' : '实测尺寸（mm，如外径×宽 / 截面，选填）'}</span>
                    <input
                      type="text"
                      value={dimension}
                      onChange={(e) => setDimension(e.target.value)}
                      placeholder={isEn ? 'e.g. 100×51 or 150×70' : '例如：100×51 或 150×70'}
                    />
                  </label>

                  <label className="visual-field">
                    <span>{isEn ? 'Rated Voltage (optional)' : '额定电压（选填）'}</span>
                    <select value={voltage} onChange={(e) => setVoltage(e.target.value)}>
                      <option value="">{isEn ? 'Any Voltage' : '不限电压'}</option>
                      {STANDARD_VOLTAGES.filter((v) => ['12V', '24V', '36V', '48V'].includes(v)).map(
                        (v) => (
                          <option key={v} value={v}>
                            {v}
                          </option>
                        ),
                      )}
                    </select>
                  </label>
                </div>

                <div className="visual-quick-dims" aria-label={isEn ? 'Common catalog sizes' : '目录高频尺寸快选'}>
                  <span>{isEn ? 'Common sizes:' : '目录常见尺寸：'}</span>
                  {COMMON_WHEEL_DIMENSIONS.map((dimLabel) => (
                    <button
                      key={dimLabel}
                      type="button"
                      className={dimension === dimLabel ? 'visual-dim-btn active' : 'visual-dim-btn'}
                      onClick={() => setDimension(dimension === dimLabel ? '' : dimLabel)}
                    >
                      {dimLabel}
                    </button>
                  ))}
                </div>

                <div className="visual-spec-row">
                  <label className="visual-field">
                    <span>{isEn ? 'Part System (optional)' : '配件所属系统（选填）'}</span>
                    <select value={category} onChange={(e) => setCategory(e.target.value)}>
                      <option value="">{isEn ? 'All Systems' : '全部系统'}</option>
                      {categories.map((c) => (
                        <option key={c.name} value={c.name}>
                          {translateCategory(c.name, lang)} ({c.count})
                        </option>
                      ))}
                    </select>
                  </label>

                  <label className="visual-field">
                    <span>{isEn ? 'Brand / Bore / Notes (optional)' : '车型品牌 / 轴承内径备注（选填）'}</span>
                    <input
                      type="text"
                      value={notes}
                      onChange={(e) => setNotes(e.target.value)}
                      placeholder={isEn ? 'e.g. 2T electric pallet truck, PU wheel' : '例如：2T 电动托盘车聚氨酯轮'}
                    />
                  </label>
                </div>

                <div className="visual-action-bar">
                  <button
                    type="button"
                    className="visual-btn-primary"
                    disabled={Boolean(loadingMode)}
                    onClick={handleIdentifyPhoto}
                  >
                    {loadingMode === 'ai'
                      ? isEn
                        ? 'Analyzing photo…'
                        : '正在 AI 识图匹配…'
                      : isEn
                        ? 'AI Identify Photo & Match'
                        : 'AI 识图匹配目录'}
                  </button>
                  <button
                    type="button"
                    className="visual-btn-secondary"
                    disabled={Boolean(loadingMode)}
                    onClick={handleSpecDirectMatch}
                  >
                    {loadingMode === 'spec'
                      ? isEn
                        ? 'Matching specs…'
                        : '正在筛查…'
                      : isEn
                        ? 'Match by Size & Voltage'
                        : '按尺寸 / 电压直查目录'}
                  </button>
                  {(photoPreview || dimension || voltage || category || notes || result) && (
                    <button
                      type="button"
                      className="visual-btn-ghost"
                      onClick={clearAll}
                    >
                      {isEn ? 'Reset' : '清空'}
                    </button>
                  )}
                </div>

                {error && (
                  <div className="ask-error" role="alert">
                    <strong>{isEn ? 'Notice: ' : '提示：'}</strong>
                    <span>{error}</span>
                  </div>
                )}
              </div>
            </div>

            {/* Right column: AI clues + matched catalog SKUs + manual verification desk */}
            <div className="visual-result-col">
              {result?.analysis && (
                <div className="visual-ai-card" aria-live="polite">
                  <div className="visual-ai-head">
                    <strong>
                      {isEn ? 'AI Visual Clues (Reference Only)' : 'AI 识图提取线索（仅供参考）'}
                    </strong>
                    <span>{translateCategory(result.analysis.atsCategory, lang) || result.analysis.atsCategory}</span>
                  </div>
                  <p className="visual-ai-type">
                    <strong>{isEn ? 'Suspected Part: ' : '疑似部件：'}</strong>
                    {result.analysis.partType}
                  </p>
                  {result.analysis.detectedCodes?.length > 0 && (
                    <p className="visual-ai-codes">
                      <strong>{isEn ? 'Visible Codes / Markings: ' : '识别到的铭牌 / 钢印号：'}</strong>
                      <code>{result.analysis.detectedCodes.join(' · ')}</code>
                    </p>
                  )}
                  {result.analysis.visualClues && (
                    <p className="visual-ai-clues">{result.analysis.visualClues}</p>
                  )}
                  <p className="visual-ai-disclaimer">
                    {result.analysis.confidenceNote ||
                      (isEn
                        ? 'Photo recognition provides a shortlist only. Final dimensions and fitment must be verified with our team before ordering.'
                        : '注：识图结果仅用于缩小候选范围，最终安装尺寸与车型适配请通过官方渠道人工核对确认。')}
                  </p>
                </div>
              )}

              {result ? (
                <div className="visual-matches-section" aria-live="polite">
                  <div className="visual-matches-head">
                    <strong>
                      {isEn
                        ? `Matched Catalog Shortlist (${matches.length})`
                        : `目录匹配候选货号（共 ${matches.length} 件）`}
                    </strong>
                    <span>
                      {isEn ? 'Real 464-SKU Inventory' : '来自 464 件真实在售目录'}
                    </span>
                  </div>

                  {matches.length === 0 ? (
                    <p className="visual-empty-msg">
                      {isEn
                        ? 'No direct catalog match for these exact dimensions/clues yet. Send your photo & measurements to our team below for manual sourcing.'
                        : '当前条件暂未在 464 件目录中直接命中。请直接点击下方官方通道发送照片与实测尺寸，由人工为您核对替换件。'}
                    </p>
                  ) : (
                    <ul className="visual-match-list">
                      {matches.map(({ product, matchReasons }) => {
                        const displayTitle = getDisplayProductName(product, titleLang)
                        const inBasket = basketSkus.has(product.sku)
                        const inCompare = compareSkus.includes(product.sku)
                        return (
                          <li key={product.sku} className="visual-match-item">
                            <div className="visual-match-thumb">
                              {(product.featuredStudioImage || product.images?.[0]) ? (
                                <img
                                  src={product.featuredStudioImage || product.images[0]}
                                  alt={displayTitle}
                                  loading="lazy"
                                  referrerPolicy="no-referrer"
                                />
                              ) : (
                                <span>{isEn ? 'No Img' : '无图'}</span>
                              )}
                            </div>
                            <div className="visual-match-info">
                              <div className="visual-match-top">
                                <span className="sku">{product.sku}</span>
                                <span className="meta-sep" aria-hidden="true">·</span>
                                <span className="group">{translateCategory(product.group, lang)}</span>
                                <strong className="visual-match-price">
                                  {formatPriceByLang(product.price, lang)}
                                </strong>
                              </div>
                              <p className="visual-match-title" title={displayTitle}>
                                {displayTitle}
                              </p>
                              <div className="visual-match-meta">
                                {matchReasons?.length > 0 && (
                                  <span>{matchReasons.slice(0, 2).join(' · ')}</span>
                                )}
                                {product.vehicles?.length > 0 && (
                                  <span>
                                    {' · '}
                                    {product.vehicles
                                      .slice(0, 2)
                                      .map((v) => translateVehicle(v, lang))
                                      .join(' / ')}
                                  </span>
                                )}
                              </div>
                              <div className="visual-match-actions">
                                <button
                                  type="button"
                                  className={inBasket ? 'card-basket-btn added' : 'card-basket-btn'}
                                  onClick={() => onAddToBasket?.(product, 1)}
                                >
                                  {inBasket
                                    ? isEn
                                      ? '✓ Added'
                                      : '✓ 已加单'
                                    : isEn
                                      ? '+ Quote'
                                      : '+ 加入询价'}
                                </button>
                                <button
                                  type="button"
                                  className={inCompare ? 'card-compare-btn active' : 'card-compare-btn'}
                                  onClick={() => onToggleCompare?.(product)}
                                >
                                  {inCompare
                                    ? isEn
                                      ? '✓ Compare'
                                      : '✓ 已对比'
                                    : isEn
                                      ? 'Compare'
                                      : '对比'}
                                </button>
                                <button
                                  type="button"
                                  className="card-detail-btn"
                                  onClick={() => {
                                    onClose?.()
                                    onSelectSku?.(product.sku)
                                  }}
                                >
                                  {isEn ? 'Details' : '详情'}
                                </button>
                              </div>
                            </div>
                          </li>
                        )
                      })}
                    </ul>
                  )}
                </div>
              ) : (
                <div className="visual-placeholder-guide">
                  <h3>{isEn ? 'How Photo & Spec Lookup Works' : '怎么用最快找到替换件？'}</h3>
                  <ol>
                    <li>
                      {isEn
                        ? 'Upload a clear shot of the old wheel, controller, battery label, or truck nameplate and click AI Identify.'
                        : '拍一张旧轮子、电瓶标签、手柄或整车铭牌照片拖入左侧，点击「AI 识图匹配目录」。'}
                    </li>
                    <li>
                      {isEn
                        ? 'Already measured with a caliper? Type outer diameter × width (e.g. 100×51) or pick 24V / 48V for instant catalog filtering.'
                        : '如果手头已用卡尺量过尺寸（如 100×51）或知道电压（24V / 48V），无需传图即可一键直查目录。'}
                    </li>
                    <li>
                      {isEn
                        ? 'Need exact bearing bore or OEM cross-reference? Forward your measurements & photo directly to ATS engineers below.'
                        : '需要核对轴承内径、安装孔距或原厂替代关系时，可一键将实测数据发往官方 WhatsApp / 邮箱人工核型。'}
                    </li>
                  </ol>
                </div>
              )}

              {/* Direct manual photo verification channel (ATS official contact only) */}
              <div className="visual-manual-desk">
                <div className="visual-manual-head">
                  <strong>
                    {isEn
                      ? 'Confirm Exact Fitment with ATS Team'
                      : '需要人工看图确认精准适配？'}
                  </strong>
                  <span>
                    {isEn
                      ? 'Pre-fills your measured specs & notes'
                      : '自动带入您填写的尺寸、电压与备注'}
                  </span>
                </div>
                <div className="visual-manual-links">
                  <a
                    href={manualLinks.whatsappUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inquiry-btn whatsapp"
                  >
                    <span>{isEn ? 'Send Photo via WhatsApp' : 'WhatsApp 发旧件照片核型'}</span>
                    <small>{OFFICIAL_CONTACT.whatsappDisplay}</small>
                  </a>
                  <a href={manualLinks.mailtoUrl} className="inquiry-btn email">
                    <span>{isEn ? 'Email Specs & Photo' : '发邮件人工核对尺寸'}</span>
                    <small>{OFFICIAL_CONTACT.email}</small>
                  </a>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
