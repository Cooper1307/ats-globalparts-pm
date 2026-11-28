import { useMemo, useState } from 'react'
import { extractProductSpecs } from '../config/specLookup.js'
import { formatPrice } from '../config/siteConfig.js'

/**
 * 多件规格对比抽屉：从询价篮里选最多 4 件，并排看规格差异。
 * 纯前端、不联网、不写库；只展示商品数据里已经有的字段，不编造规格。
 * 差异行高亮：同一行里值不完全相同的，加 .spec-diff 类。
 */
export default function SpecCompareDrawer({
  open,
  items = [],
  catalog = [],
  lang = 'zh',
  onClose,
}) {
  const [selected, setSelected] = useState([])
  const max = 4

  // 询价篮只存 sku/name/price/qty，规格字段按 sku 从目录补全（不编造）
  // sku 归一化：忽略大小写与空格，兼容批量货号输入带来的写法差异
  const normSku = (s) => String(s || '').toLowerCase().replace(/\s+/g, '')
  const enriched = useMemo(() => {
    const bySku = new Map(catalog.map((p) => [normSku(p.sku), p]))
    return items.map((it) => ({ ...(bySku.get(normSku(it.sku)) || {}), ...it }))
  }, [catalog, items])

  const rows = useMemo(() => {
    return [
      {
        key: 'name',
        label: lang === 'zh' ? '品名' : 'Product',
        value: (p) => p.cleanNameEn || p.name || p.shortName || '-',
      },
      {
        key: 'sku',
        label: lang === 'zh' ? '货号' : 'SKU',
        value: (p) => p.sku || '-',
      },
      {
        key: 'price',
        label: lang === 'zh' ? '参考单价' : 'Unit price',
        value: (p) => (p.price ? formatPrice(p.price) : '-'),
      },
      {
        key: 'capacity',
        label: lang === 'zh' ? '载重' : 'Capacity',
        value: (p) => p.capacity || '-',
      },
      {
        key: 'vehicles',
        label: lang === 'zh' ? '适用车型' : 'Vehicles',
        value: (p) => (Array.isArray(p.vehicles) ? p.vehicles.join(', ') : p.vehicles || '-'),
      },
      {
        key: 'category',
        label: lang === 'zh' ? '分类' : 'Category',
        value: (p) => p.categories || p.subCategory || '-',
      },
      {
        key: 'voltage',
        label: lang === 'zh' ? '电压' : 'Voltage',
        value: (p) => {
          const s = extractProductSpecs(p)
          return s.voltages.length ? s.voltages.join(', ') : '-'
        },
      },
      {
        key: 'dimension',
        label: lang === 'zh' ? '尺寸' : 'Dimensions',
        value: (p) => {
          const s = extractProductSpecs(p)
          return s.dimensions.length ? s.dimensions.slice(0, 3).join(', ') : '-'
        },
      },
    ]
  }, [enriched, lang])

  if (!open) return null

  const picked = enriched.filter((it) => selected.includes(it.sku || it.id))

  const toggle = (key) => {
    setSelected((prev) => {
      if (prev.includes(key)) return prev.filter((k) => k !== key)
      if (prev.length >= max) return prev
      return [...prev, key]
    })
  }

  return (
    <div className="drawer-backdrop" onMouseDown={onClose}>
      <aside
        className="drawer compare-drawer"
        onMouseDown={(e) => e.stopPropagation()}
        aria-label={lang === 'zh' ? '规格对比' : 'Spec comparison'}
      >
        <div className="drawer-head">
          <div>
            <span className="eyebrow">
              {lang === 'zh' ? '选型辅助 · 最多 4 件' : 'Selection aid · up to 4 items'}
            </span>
            <h2>{lang === 'zh' ? '规格对比' : 'Compare Specs'}</h2>
          </div>
          <button type="button" className="close-button" onClick={onClose} aria-label="Close">
            ×
          </button>
        </div>

        <div className="drawer-body">
          {items.length === 0 ? (
            <div className="basket-empty">
              <p>
                {lang === 'zh'
                  ? '询价单还是空的。先把要对比的商品加入询价单，再回来对比。'
                  : 'Your quote list is empty. Add items to the quote list first, then compare them here.'}
              </p>
            </div>
          ) : (
            <>
              <div className="compare-picker">
                {enriched.map((it) => {
                  const key = it.sku || it.id
                  const on = selected.includes(key)
                  return (
                    <button
                      type="button"
                      key={key}
                      className={`compare-chip ${on ? 'on' : ''}`}
                      onClick={() => toggle(key)}
                      disabled={!on && selected.length >= max}
                    >
                      {on ? '✓ ' : ''}
                      {(it.cleanNameEn || it.name || it.sku || String(it.id)).slice(0, 38)}
                    </button>
                  )
                })}
              </div>

              {picked.length === 0 ? (
                <p className="compare-hint">
                  {lang === 'zh' ? '点上面的商品名加入对比（最多 4 件）。' : 'Pick up to 4 items above to compare.'}
                </p>
              ) : (
                <div className="compare-table-wrap">
                  <table className="spec-compare-table">
                    <thead>
                      <tr>
                        <th>{lang === 'zh' ? '项目' : 'Spec'}</th>
                        {picked.map((p) => (
                          <th key={p.sku || p.id}>{p.sku || p.id}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {rows.map((row) => {
                        const vals = picked.map((p) => String(row.value(p)))
                        const diff = new Set(vals).size > 1
                        return (
                          <tr key={row.key} className={diff ? 'spec-diff' : ''}>
                            <th>{row.label}</th>
                            {vals.map((v, i) => (
                              <td key={i}>{v}</td>
                            ))}
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                  <p className="compare-note">
                    {lang === 'zh'
                      ? '蓝色行表示所选商品在该项上不一致。规格取自目录数据，以实际报价单为准。'
                      : 'Highlighted rows differ across selected items. Specs come from catalogue data; confirm in the quotation.'}
                  </p>
                </div>
              )}
            </>
          )}
        </div>
      </aside>
    </div>
  )
}
