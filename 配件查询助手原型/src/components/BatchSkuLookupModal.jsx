import { useEffect, useMemo, useRef, useState } from 'react'
import {
  OFFICIAL_CONTACT,
  formatPriceByLang,
  translateCategory,
} from '../config/siteConfig.js'
import { getDisplayProductName } from '../config/quoteExport.js'
import {
  SAMPLE_BOM_CSV_TEMPLATE,
  buildBatchMatchReportCsv,
  buildUnmatchedSourcingLinks,
  matchBatchSkuEntries,
  parseBatchSkuInput,
  parseSpreadsheetBomText,
} from '../config/buyerWorkflow.js'

const SAMPLE_BOM_TEXT = [
  'TZ09-D075 x 4',
  'AC15, 1',
  'kt620\t2',
  '6-EVF-59T-B x 6',
  'CUSTOM-OEM-9988 x 3',
].join('\n')

const MAX_UPLOAD_BYTES = 2 * 1024 * 1024

export default function BatchSkuLookupModal({
  open,
  lang = 'zh',
  catalogTransLang = '',
  catalogProducts = [], // 静态模式：全量 464 商品（非空则本地匹配，不走 /api）
  onClose,
  onAddBatchToBasket,
  onInspectSku,
  onToggleCompare,
  compareSkus = [],
}) {
  const [inputText, setInputText] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [lookupResult, setLookupResult] = useState(null)
  const [qtyMap, setQtyMap] = useState({})
  const [selectedMap, setSelectedMap] = useState({})
  const [addedFeedback, setAddedFeedback] = useState('')
  const [uploadMeta, setUploadMeta] = useState(null)
  const [isDragging, setIsDragging] = useState(false)
  const fileInputRef = useRef(null)

  useEffect(() => {
    if (!open) return
    const onKey = (event) => {
      if (event.key === 'Escape') onClose?.()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onClose])

  const activeTitleLang = catalogTransLang || lang
  const isEn = lang === 'en'

  const triggerDownload = (content, filename, mimeType = 'text/csv;charset=utf-8;') => {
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

  const runLookup = async (textOverride = null, entriesOverride = null) => {
    const hasEntries = Array.isArray(entriesOverride) && entriesOverride.length > 0
    const payloadText = typeof textOverride === 'string' ? textOverride : inputText
    if (!hasEntries && !payloadText.trim()) {
      setError(
        isEn
          ? 'Please paste at least one part number or upload a CSV/TSV purchase list.'
          : '请先粘贴至少一个货号，或上传 CSV / TSV 采购表。',
      )
      return
    }
    setLoading(true)
    setError('')
    setAddedFeedback('')
    try {
      // 静态模式：本地匹配（464 条 products.json 已在前端），无 Node 服务
      if (Array.isArray(catalogProducts) && catalogProducts.length > 0) {
        const parsedEntries = hasEntries
          ? entriesOverride
          : parseBatchSkuInput(payloadText)
        if (parsedEntries.length === 0) {
          throw new Error(
            isEn ? 'No valid SKU entries parsed.' : '未解析到有效货号',
          )
        }
        const limited = parsedEntries.slice(0, 80)
        const result = matchBatchSkuEntries(catalogProducts, limited)
        setLookupResult({
          totalInputCount: result.totalInputCount,
          matchedCount: result.matchedCount,
          unmatchedCount: result.unmatchedCount,
          matched: result.matched,
          unmatched: result.unmatched,
        })
        const nextQty = {}
        const nextSel = {}
        for (const row of result.matched || []) {
          nextQty[row.product.sku] = row.requestedQty || 1
          nextSel[row.product.sku] = true
        }
        setQtyMap(nextQty)
        setSelectedMap(nextSel)
        return
      }
      const res = await fetch('/api/products/batch-lookup', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(
          hasEntries
            ? { entries: entriesOverride, lang }
            : { text: payloadText, lang },
        ),
      })
      const data = await res.json().catch(() => ({}))
      if (!res.ok) {
        throw new Error(data.error || (isEn ? 'Batch lookup failed' : '批量匹配失败'))
      }
      setLookupResult(data)
      const nextQty = {}
      const nextSel = {}
      for (const row of data.matched || []) {
        nextQty[row.product.sku] = row.requestedQty || 1
        nextSel[row.product.sku] = true
      }
      setQtyMap(nextQty)
      setSelectedMap(nextSel)
    } catch (err) {
      setError(err.message || (isEn ? 'Network error' : '网络请求失败'))
    } finally {
      setLoading(false)
    }
  }

  const processUploadedFile = async (file) => {
    if (!file) return
    if (file.size > MAX_UPLOAD_BYTES) {
      setError(
        isEn
          ? 'File exceeds 2 MB limit. Please upload a compact CSV or TSV sheet.'
          : '文件超过 2 MB 上限，请精简后上传 CSV / TSV 采购表。',
      )
      return
    }

    try {
      const rawText = await file.text()
      const parsed = parseSpreadsheetBomText(rawText)
      if (!parsed.entries.length) {
        setError(
          isEn
            ? 'No valid SKU column detected in this file. Check that part numbers are in the first column or under a "SKU" header.'
            : '未能从该表格中识别有效货号列，请确认第一列为货号或表头包含 SKU / 货号。',
        )
        return
      }

      const previewLines = parsed.entries.map((entry) =>
        entry.lineNote
          ? `${entry.rawCode}\t${entry.requestedQty}\t${entry.lineNote}`
          : `${entry.rawCode}\t${entry.requestedQty}`,
      )
      setInputText(previewLines.join('\n'))
      setUploadMeta({
        fileName: file.name,
        rowCount: parsed.entries.length,
        hasQtyCol: parsed.detectedColumns.qtyCol >= 0,
        hasNoteCol: parsed.detectedColumns.noteCol >= 0,
        skippedRows: parsed.skippedRows,
      })
      await runLookup(previewLines.join('\n'), parsed.entries)
    } catch {
      setError(
        isEn
          ? 'Unable to read this file. Please save it as UTF-8 CSV or TSV and try again.'
          : '读取文件失败，请将其另存为 UTF-8 编码的 CSV 或 TSV 后重试。',
      )
    }
  }

  const handleFileChange = (event) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (file) processUploadedFile(file)
  }

  const handleDrop = (event) => {
    event.preventDefault()
    setIsDragging(false)
    const file = event.dataTransfer?.files?.[0]
    if (file) processUploadedFile(file)
  }

  const selectedMatchedRows = useMemo(() => {
    if (!lookupResult?.matched) return []
    return lookupResult.matched.filter((row) => selectedMap[row.product.sku])
  }, [lookupResult, selectedMap])

  const unmatchedLinks = useMemo(() => {
    if (!lookupResult?.unmatched?.length) return null
    return buildUnmatchedSourcingLinks(lookupResult.unmatched, lang)
  }, [lookupResult, lang])

  if (!open) return null

  const handleAddAllSelected = () => {
    if (selectedMatchedRows.length === 0) return
    const itemsToAdd = selectedMatchedRows.map((row) => ({
      ...row.product,
      lineNote: row.lineNote || '',
      qty: Math.max(1, Number(qtyMap[row.product.sku]) || 1),
    }))
    onAddBatchToBasket?.(itemsToAdd)
    const totalPcs = itemsToAdd.reduce((sum, item) => sum + item.qty, 0)
    setAddedFeedback(
      isEn
        ? `Added ${itemsToAdd.length} SKU(s) (${totalPcs} pcs) to your Quote List.`
        : `已将 ${itemsToAdd.length} 款货号（共 ${totalPcs} 件）合并加入询价单。`,
    )
  }

  const handleExportMatchReport = () => {
    if (!lookupResult) return
    const csv = buildBatchMatchReportCsv({
      matched: lookupResult.matched.map((row) => ({
        ...row,
        requestedQty: Math.max(1, Number(qtyMap[row.product.sku]) || row.requestedQty || 1),
      })),
      unmatched: lookupResult.unmatched || [],
      lang,
    })
    const dateTag = new Date().toISOString().slice(0, 10).replace(/-/g, '')
    triggerDownload(csv, `ATS_BOM_Match_Report_${dateTag}.csv`, 'text/csv;charset=utf-8;')
  }

  return (
    <div className="drawer-backdrop modal-backdrop" onMouseDown={onClose}>
      <section
        className="batch-lookup-modal"
        role="dialog"
        aria-modal="true"
        aria-label={isEn ? 'Batch BOM SKU Lookup' : '批量粘贴货号与采购表查件'}
        onMouseDown={(e) => e.stopPropagation()}
      >
        <div className="drawer-head">
          <div>
            <span className="eyebrow">
              {isEn ? 'BOM / CSV SPREADSHEET MATCHER · 464 SKUS' : '批量采购表上传与货号核对 · 直连全店 464 件'}
            </span>
            <h2>{isEn ? 'Batch SKU Paste & CSV Upload' : '批量粘贴货号 / 上传 CSV 采购表'}</h2>
          </div>
          <button
            type="button"
            className="close-button"
            onClick={onClose}
            aria-label={isEn ? 'Close batch lookup' : '关闭批量查件'}
          >
            ×
          </button>
        </div>

        <div className="batch-modal-body">
          <div
            className={isDragging ? 'bom-upload-dropzone dragging' : 'bom-upload-dropzone'}
            onDragOver={(e) => {
              e.preventDefault()
              setIsDragging(true)
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,.tsv,.txt,text/csv,text/tab-separated-values,text/plain"
              className="sr-only"
              onChange={handleFileChange}
              aria-label={isEn ? 'Upload CSV or TSV purchase list' : '上传 CSV 或 TSV 采购清单'}
            />
            <div className="bom-upload-copy">
              <strong>
                {isEn
                  ? 'Upload Purchase List (.csv / .tsv)'
                  : '上传 CSV / TSV 采购表直接批量核对'}
              </strong>
              <span>
                {isEn
                  ? 'Auto-detects SKU, Qty, and optional Line Note columns (max 2 MB, up to 80 lines).'
                  : '自动识别货号、数量与单品备注列（支持 Excel 导出的 CSV/TSV，单次最多 80 行）。'}
              </span>
            </div>
            <div className="bom-upload-actions">
              <button
                type="button"
                className="batch-sample-btn"
                onClick={() => fileInputRef.current?.click()}
              >
                {isEn ? 'Choose CSV / TSV File' : '选择本地采购表'}
              </button>
              <button
                type="button"
                className="batch-clear-btn"
                onClick={() =>
                  triggerDownload(
                    SAMPLE_BOM_CSV_TEMPLATE,
                    'ATS_Sample_BOM_Template.csv',
                    'text/csv;charset=utf-8;',
                  )
                }
              >
                {isEn ? 'Download Sample CSV' : '下载标准模板 (.csv)'}
              </button>
            </div>
          </div>

          {uploadMeta && (
            <div className="bom-upload-summary" role="status">
              <span>
                {isEn
                  ? `Loaded "${uploadMeta.fileName}": ${uploadMeta.rowCount} unique SKU row(s) (${uploadMeta.hasQtyCol ? 'Qty column detected' : 'Default qty 1'}${uploadMeta.hasNoteCol ? ' · Line notes imported' : ''}).`
                  : `已解析「${uploadMeta.fileName}」：共 ${uploadMeta.rowCount} 条去重货号（${uploadMeta.hasQtyCol ? '已识别数量列' : '默认数量 1'}${uploadMeta.hasNoteCol ? ' · 已带入单品备注列' : ''}）。`}
              </span>
            </div>
          )}

          <div className="batch-input-panel">
            <div className="batch-input-head">
              <label htmlFor="batch-sku-textarea">
                {isEn
                  ? 'Or paste part numbers / Excel rows directly (SKU + Qty)'
                  : '或直接粘贴多行货号 / 从 Excel 复制「货号 + 数量」两列'}
              </label>
              <div className="batch-input-tools">
                <button
                  type="button"
                  className="batch-sample-btn"
                  onClick={() => {
                    setUploadMeta(null)
                    setInputText(SAMPLE_BOM_TEXT)
                    runLookup(SAMPLE_BOM_TEXT)
                  }}
                >
                  {isEn ? 'Try Sample BOM' : '填入示例清单并匹配'}
                </button>
                {inputText && (
                  <button
                    type="button"
                    className="batch-clear-btn"
                    onClick={() => {
                      setInputText('')
                      setUploadMeta(null)
                      setLookupResult(null)
                      setError('')
                      setAddedFeedback('')
                    }}
                  >
                    {isEn ? 'Clear' : '清空'}
                  </button>
                )}
              </div>
            </div>

            <textarea
              id="batch-sku-textarea"
              rows={5}
              value={inputText}
              onChange={(e) => {
                setInputText(e.target.value)
                setUploadMeta(null)
              }}
              placeholder={
                isEn
                  ? 'Examples (one per line):\nTZ09-D075 x 4\nAC15, 2\nkt620\t5\n6-EVF-59T-B'
                  : '支持多种常见格式（每行一条）：\nTZ09-D075 x 4\nAC15, 2\nkt620\t5\n6-EVF-59T-B'
              }
            />

            <div className="batch-input-foot">
              <span className="batch-format-hint">
                {isEn
                  ? 'Hyphen & space tolerant (e.g. TZ09D075 -> TZ09-D075). Duplicate SKUs auto-sum quantities.'
                  : '自动忽略连字符与空格差异（如 TZ09D075 命中 TZ09-D075），重复货号自动累加数量。'}
              </span>
              <button
                type="button"
                className="batch-run-btn"
                disabled={loading}
                onClick={() => runLookup()}
              >
                {loading
                  ? (isEn ? 'Matching 464 SKUs…' : '正在检索全店 464 件…')
                  : (isEn ? 'Match Part List →' : '开始批量匹配 →')}
              </button>
            </div>
          </div>

          {error && <p className="error-banner">{error}</p>}
          {addedFeedback && (
            <div className="batch-success-banner" role="status">
              <span>{addedFeedback}</span>
            </div>
          )}

          {lookupResult && (
            <div className="batch-results-stack">
              <div className="batch-summary-strip">
                <div className="batch-stat">
                  <span>{isEn ? 'Parsed Codes' : '识别条目'}</span>
                  <strong>{lookupResult.totalInputCount}</strong>
                </div>
                <div className="batch-stat matched">
                  <span>{isEn ? 'In-Catalog Matched' : '已命中在售'}</span>
                  <strong>{lookupResult.matchedCount}</strong>
                </div>
                <div className="batch-stat unmatched">
                  <span>{isEn ? 'Unmatched / Custom Sourcing' : '未命中 / 待人工寻源'}</span>
                  <strong>{lookupResult.unmatchedCount}</strong>
                </div>
              </div>

              <div className="batch-report-bar">
                <span className="batch-format-hint">
                  {isEn
                    ? 'Export the full matched & unmatched cross-reference table for internal review or supplier follow-up.'
                    : '可将本次已命中与未命中清单合并导出为对照表，方便留档或发给业务复核。'}
                </span>
                <button
                  type="button"
                  className="batch-sample-btn"
                  onClick={handleExportMatchReport}
                >
                  {isEn ? 'Export Match Report (.csv)' : '导出匹配对照表 (.csv)'}
                </button>
              </div>

              {lookupResult.matched.length > 0 && (
                <div className="batch-section-card">
                  <div className="batch-section-head">
                    <h3>
                      {isEn
                        ? `Matched In-Catalog Parts (${lookupResult.matched.length})`
                        : `已命中在售货号（${lookupResult.matched.length} 款）`}
                    </h3>
                    <button
                      type="button"
                      className="batch-add-all-btn"
                      disabled={selectedMatchedRows.length === 0}
                      onClick={handleAddAllSelected}
                    >
                      {isEn
                        ? `Add Selected (${selectedMatchedRows.length}) to Quote List`
                        : `一键将所选 ${selectedMatchedRows.length} 款加入询价单`}
                    </button>
                  </div>

                  <div className="batch-table-wrap">
                    <table className="batch-table">
                      <thead>
                        <tr>
                          <th className="col-check">
                            <input
                              type="checkbox"
                              aria-label={isEn ? 'Select all matched' : '全选已命中商品'}
                              checked={
                                lookupResult.matched.length > 0 &&
                                selectedMatchedRows.length === lookupResult.matched.length
                              }
                              onChange={(e) => {
                                const checked = e.target.checked
                                const next = {}
                                for (const row of lookupResult.matched) {
                                  next[row.product.sku] = checked
                                }
                                setSelectedMap(next)
                              }}
                            />
                          </th>
                          <th>{isEn ? 'Input → Matched SKU' : '输入代码 → 命中货号'}</th>
                          <th>{isEn ? 'Part Name & System' : '商品名称与分类'}</th>
                          <th className="num">{isEn ? 'Ref. Price' : '参考单价'}</th>
                          <th className="num">{isEn ? 'Qty' : '数量'}</th>
                          <th>{isEn ? 'Action' : '操作'}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {lookupResult.matched.map((row) => {
                          const p = row.product
                          const displayTitle = getDisplayProductName(p, activeTitleLang)
                          const isCompared = compareSkus.includes(p.sku)
                          return (
                            <tr key={p.sku}>
                              <td className="col-check">
                                <input
                                  type="checkbox"
                                  checked={Boolean(selectedMap[p.sku])}
                                  onChange={(e) =>
                                    setSelectedMap((prev) => ({ ...prev, [p.sku]: e.target.checked }))
                                  }
                                  aria-label={p.sku}
                                />
                              </td>
                              <td>
                                <div className="batch-sku-cell">
                                  <span className="batch-input-code">{row.inputCode}</span>
                                  <strong className="sku">{p.sku}</strong>
                                </div>
                              </td>
                              <td>
                                <button
                                  type="button"
                                  className="batch-title-link"
                                  onClick={() => onInspectSku?.(p.sku)}
                                >
                                  {displayTitle}
                                </button>
                                <div className="batch-sub-meta">
                                  {translateCategory(p.group, lang)}
                                  {row.matchType === 'title_code'
                                    ? (isEn ? ' · Matched via Part No. in Title' : ' · 按标题件号命中')
                                    : ''}
                                  {row.lineNote ? ` · ${row.lineNote}` : ''}
                                </div>
                              </td>
                              <td className="num">{formatPriceByLang(p.price, lang)}</td>
                              <td className="num">
                                <input
                                  type="number"
                                  min="1"
                                  max="9999"
                                  className="batch-qty-input"
                                  value={qtyMap[p.sku] ?? 1}
                                  onChange={(e) =>
                                    setQtyMap((prev) => ({
                                      ...prev,
                                      [p.sku]: Math.max(1, Number(e.target.value) || 1),
                                    }))
                                  }
                                  aria-label={`${p.sku} ${isEn ? 'quantity' : '数量'}`}
                                />
                              </td>
                              <td>
                                <button
                                  type="button"
                                  className={isCompared ? 'batch-mini-btn active' : 'batch-mini-btn'}
                                  onClick={() => onToggleCompare?.(p)}
                                >
                                  {isCompared
                                    ? (isEn ? '✓ Comparing' : '✓ 已对比')
                                    : (isEn ? 'Compare' : '加入对比')}
                                </button>
                              </td>
                            </tr>
                          )
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {lookupResult.unmatched.length > 0 && unmatchedLinks && (
                <div className="batch-unmatched-card">
                  <div className="batch-section-head">
                    <div>
                      <h3>
                        {isEn
                          ? `Unmatched / Custom Sourcing Codes (${lookupResult.unmatched.length})`
                          : `未命中货号 · 可直接转人工寻源（${lookupResult.unmatched.length} 款）`}
                      </h3>
                      <p className="batch-unmatched-note">
                        {isEn
                          ? 'These codes are not directly indexed in the 464-SKU online list. Forward them directly to our team for cross-reference or factory sourcing.'
                          : '以下货号暂未收录在 464 条在线目录中，不会静默丢失；点击下方即可带齐货号与数量直连 ATS 团队人工核查。'}
                      </p>
                    </div>
                  </div>
                  <div className="batch-unmatched-list">
                    {lookupResult.unmatched.map((item) => (
                      <div key={item.rawCode} className="batch-unmatched-item">
                        <span className="mono">{item.rawCode}</span>
                        <span className="batch-unmatched-qty">
                          × {item.requestedQty}
                        </span>
                        {item.lineNote && <span className="batch-unmatched-note-chip">{item.lineNote}</span>}
                      </div>
                    ))}
                  </div>
                  <div className="batch-unmatched-actions">
                    <a
                      className="inquiry-btn whatsapp"
                      href={unmatchedLinks.whatsappUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      <span>{isEn ? 'Send Unmatched List via WhatsApp' : '未命中货号转 WhatsApp 人工核查'}</span>
                      <small>{OFFICIAL_CONTACT.whatsappDisplay}</small>
                    </a>
                    <a className="inquiry-btn email" href={unmatchedLinks.mailtoUrl}>
                      <span>{isEn ? 'Send Unmatched List via Email' : '未命中货号发官方邮件寻源'}</span>
                      <small>{OFFICIAL_CONTACT.email}</small>
                    </a>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </section>
    </div>
  )
}
