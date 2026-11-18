import { useState } from 'react'
import { formatPriceByLang, translateCategory } from '../config/siteConfig.js'

const BUCKET_EN_MAP = {
  machineInParts: {
    title: 'Complete Machines Misplaced in Spare Parts (Wheels / Body / Handles)',
    rule: 'Rule 1 & 3: Whole machines with "Wheeled / 4-Wheel / PU Tires / Roll Handler" in title returned to Complete Machines',
  },
  batteryAndElectrical: {
    title: 'Batteries, Motors, Controllers & Lights Scattered Across Categories',
    rule: 'Rule 3 & 4: Created dedicated "Electrical & Batteries" category; fixed "Plastic Body" batteries in Body & "Sealed" batteries in Seal Kits',
  },
  axleAndForks: {
    title: 'Steering Knuckles, Hubs, Tie Rods & King Pins Misplaced in Wheels / Machines',
    rule: 'Rule 1: Steering axles, knuckles, hubs, tie rods, and king pins consolidated into "Body & Frame Parts"',
  },
  unclassifiedAndRollers: {
    title: '9 Uncategorized SKUs & Misplaced Rollers Fully Resolved (0 Remaining)',
    rule: 'Rule 1 & 5: 8 uncategorized conveyor rollers/ball units moved to Wheels & Castors; 1 handheld terminal moved to Complete Machines',
  },
  handleAndBrake: {
    title: 'Emergency Switches & Brake Cylinders Consolidated into Controls',
    rule: 'Rule 1: Emergency stop switches and hydraulic brake master/wheel cylinders unified under "Controls & Switches"',
  },
}

const FLAG_LABELS_ZH = {
  removed_marketing_spam: '去营销废词/多国别名',
  stripped_warranty_claim: '移除未核定质保承诺',
  flagged_unverified_ce: '标出待核实 CE 字样',
  sanitized_supplier_brand: '替换误挂供应商名为 ATS',
  synthesized_clean_title: '中英文规范命名',
}

const FLAG_LABELS_EN = {
  removed_marketing_spam: 'Stripped spam/aliases',
  stripped_warranty_claim: 'Removed unapproved warranty',
  flagged_unverified_ce: 'Flagged unverified CE',
  sanitized_supplier_brand: 'Replaced leaked brand with ATS',
  synthesized_clean_title: 'Standardized CN/EN title',
  '去营销废词': 'Stripped spam words',
  '去外语堆砌词': 'Stripped multilingual aliases',
  '去未拍板质保': 'Stripped unapproved warranty',
  '去未核实CE': 'Flagged unverified CE',
  '替换竞品词': 'Sanitized brand to ATS',
  '精简多吨位堆砌': 'Collapsed tonnage spam',
  '精简冗余场景后缀': 'Trimmed scenario tail',
}

export default function CategoryGovernancePanel({
  governance,
  lang = 'zh',
  governedOnly = false,
  onToggleGovernedOnly,
  cleanedOnly = false,
  onToggleCleanedOnly,
  onSelectCategory,
  onSelectSku,
}) {
  const [expanded, setExpanded] = useState(false)
  const [syncApplyTitles, setSyncApplyTitles] = useState(true)

  if (!governance) return null

  const cleaning = governance.cleaning || {}
  const cleanedTitleCount = cleaning.cleanedTitleCount || 0

  const categoryRows = [
    {
      key: '整机设备',
      en: 'Complete Machines',
      noteCn: '收回 37 台因标题含 Wheeled/4-Wheel/Handler 误入轮系/车身/手柄的整机 + 1 台未分类终端',
      noteEn: 'Recovered 37 complete machines misplaced in Wheels/Body/Handles due to title keywords + 1 uncategorized terminal',
    },
    {
      key: '轮系',
      en: 'Wheels & Castors',
      noteCn: '剔除 32 台带轮整机、8 个电机电控、10 个转向节；并入 9 件输送滚筒/牛眼轮，合并「承载轮/承重轮」',
      noteEn: 'Removed 32 wheeled machines, 8 motors, 10 steering knuckles; added 9 conveyor rollers & merged load wheel synonyms',
    },
    {
      key: '电气与电池',
      en: 'Electrical & Batteries',
      noteCn: '按规则 4 新增独立大类：收拢 34 款电池/充电机、27 款电机/电控/接触器/电磁刹、6 款叉车工作灯',
      noteEn: 'New dedicated category (Rule 4): 34 traction batteries/chargers, 27 motors/controllers/contactors, 6 work lights',
    },
    {
      key: '车身',
      en: 'Body & Frame Parts',
      noteCn: '移出 31 款电池与电机；收回原错挂在轮系/整机的 13 款转向节、轮毂、横拉杆、主销与刹车蹄片',
      noteEn: 'Moved out 31 batteries/motors; recovered 13 steering knuckles, wheel hubs, tie rods, king pins & brake shoes',
    },
    {
      key: '手柄',
      en: 'Controls & Switches',
      noteCn: '移出 1 台卷材搬运车与 9 款电池/控制器/接触器；收回急停开关与液压制动分泵/总泵，清空错挂的「密封件包」',
      noteEn: 'Removed 1 roll handler & 9 batteries/controllers; consolidated emergency switches & hydraulic brake cylinders',
    },
    {
      key: '未分类',
      en: 'Uncategorized',
      noteCn: '原 CSV 漏填分类的 8 件不锈钢滚筒/牛眼轮与 1 件手持终端全部归位清零',
      noteEn: 'All 9 previously uncategorized SKUs (8 stainless rollers/ball units + 1 PDA terminal) assigned to proper categories',
    },
  ]

  const wpSyncHref = `/api/governance/wp-sync-script.php${syncApplyTitles ? '?applyTitles=1' : ''}`
  const wpSyncFilename = syncApplyTitles
    ? 'ats_sync_governed_catalog.php'
    : 'ats_sync_governed_categories.php'

  return (
    <section
      className="governance-banner"
      aria-label={
        lang === 'en'
          ? 'Catalog Category Governance & WP Sync'
          : '商品分类与标题清洗治理方案与实时核验台'
      }
    >
      <div className="governance-bar">
        <div className="governance-bar-left">
          <span className="governance-tag">
            {lang === 'zh' ? '分类 + 标题双维清洗已生效' : 'TAXONOMY & TITLE CLEANING ACTIVE'}
          </span>
          <strong>
            {lang === 'zh'
              ? `全店 ${governance.totalProducts} 条商品：纠偏错挂 ${governance.governedTotal} 条，「未分类」清零；已清洗规范标题 ${cleanedTitleCount} 条（标出待核实 CE ${cleaning.ceFlaggedCount || 0} 条）`
              : `${governance.governedTotal} / ${governance.totalProducts} Re-classified · ${cleanedTitleCount} Titles Cleaned · ${cleaning.ceFlaggedCount || 0} CE Flagged`}
          </strong>
        </div>

        <div className="governance-bar-actions">
          <button
            type="button"
            className={governedOnly ? 'gov-action-btn active' : 'gov-action-btn'}
            onClick={onToggleGovernedOnly}
          >
            {governedOnly
              ? lang === 'zh'
                ? `✓ 已纠偏分类 (${governance.governedTotal})`
                : `✓ Corrected Categories (${governance.governedTotal})`
              : lang === 'zh'
                ? `筛选分类纠偏 (${governance.governedTotal})`
                : `Filter Re-classified (${governance.governedTotal})`}
          </button>

          {onToggleCleanedOnly && (
            <button
              type="button"
              className={cleanedOnly ? 'gov-action-btn active' : 'gov-action-btn'}
              onClick={onToggleCleanedOnly}
            >
              {cleanedOnly
                ? lang === 'zh'
                  ? `✓ 已清洗标题 (${cleanedTitleCount})`
                  : `✓ Cleaned Titles (${cleanedTitleCount})`
                : lang === 'zh'
                  ? `筛选清洗标题 (${cleanedTitleCount})`
                  : `Filter Cleaned Titles (${cleanedTitleCount})`}
            </button>
          )}

          <a
            className="gov-action-btn export"
            href="/api/governance/export.csv"
            download="ATS_464_Governed_Cleaned_Mapping.csv"
          >
            {lang === 'zh' ? '下载 464 条治理解析映射表 (.csv)' : 'Download 464 Cleaned Mapping (.csv)'}
          </a>

          <div className="gov-sync-group">
            <label className="gov-sync-toggle">
              <input
                type="checkbox"
                checked={syncApplyTitles}
                onChange={(e) => setSyncApplyTitles(e.target.checked)}
              />
              <span>{lang === 'zh' ? '同步脚本含规范标题' : 'Include cleaned titles'}</span>
            </label>
            <a
              className="gov-action-btn export"
              href={wpSyncHref}
              download={wpSyncFilename}
              title={
                lang === 'en'
                  ? 'Run with wp eval-file in D:\\ats-site\\public_html to sync without touching images or URL slugs'
                  : '下载后在 D:\\ats-site\\public_html 运行 wp eval-file 即可无损同步至 WordPress 主站（不动图片与网址）'
              }
            >
              {lang === 'zh' ? '下载 WP 主站同步脚本 (.php)' : 'Download WP Sync Script (.php)'}
            </a>
          </div>

          <button
            type="button"
            className="gov-action-btn primary"
            onClick={() => setExpanded((prev) => !prev)}
          >
            {expanded
              ? lang === 'zh'
                ? '收起治理明细 ▲'
                : 'Hide Audit Details ▲'
              : lang === 'zh'
                ? '查看分类纠偏与标题清洗对比 ▼'
                : 'View Taxonomy & Title Cleaning Audit ▼'}
          </button>
        </div>
      </div>

      {expanded && (
        <div className="governance-detail">
          <div className="governance-grid">
            <div className="governance-card">
              <h3>
                {lang === 'en'
                  ? '1. Before vs. After Category Distribution (464 SKUs)'
                  : '1. 治理前后各大类商品数量对照表'}
              </h3>
              <p className="muted">
                {lang === 'en'
                  ? 'Executed in-memory following the 5 Taxonomy Governance Rules without mutating the read-only source CSV. Exportable for one-click WordPress WooCommerce sync.'
                  : '依据《20261111_类目归类规则》五条准则执行内存实时治理（不篡改根目录只读 CSV 原文件，可一键导出对照表供主站数据库同步）。'}
              </p>
              <table className="governance-table">
                <thead>
                  <tr>
                    <th>{lang === 'en' ? 'Category' : '主类目（中文 / 英文）'}</th>
                    <th>{lang === 'en' ? 'Raw CSV' : '原 CSV 数量'}</th>
                    <th>{lang === 'en' ? 'Governed' : '治理后数量'}</th>
                    <th>{lang === 'en' ? 'Key Governance Action' : '核心治理动作说明'}</th>
                  </tr>
                </thead>
                <tbody>
                  {categoryRows.map((row) => {
                    const before = governance.beforeCounts?.[row.key] || 0
                    const after = governance.afterCounts?.[row.key] || 0
                    return (
                      <tr key={row.key}>
                        <td>
                          {row.key !== '未分类' ? (
                            <button
                              type="button"
                              className="gov-cat-link"
                              onClick={() => onSelectCategory?.(row.key)}
                            >
                              <strong>{lang === 'en' ? row.en : row.key}</strong>
                              <small>{lang === 'en' ? row.key : row.en}</small>
                            </button>
                          ) : (
                            <div>
                              <strong>{lang === 'en' ? row.en : row.key}</strong>
                              <small>{lang === 'en' ? row.key : row.en}</small>
                            </div>
                          )}
                        </td>
                        <td className="num-col old-num">{before}</td>
                        <td className="num-col new-num">
                          <strong>{after}</strong>
                        </td>
                        <td className="note-col">{lang === 'en' ? row.noteEn : row.noteCn}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>

            <div className="governance-card">
              <h3>
                {lang === 'en'
                  ? '2. Root Causes & Sample Corrected SKUs (Click SKU to Inspect)'
                  : '2. 五大病灶根因与抽样核验（点击货号可直接查验）'}
              </h3>
              <div className="governance-buckets">
                {governance.buckets?.map((bucket) => {
                  const enBucket = BUCKET_EN_MAP[bucket.id]
                  return (
                    <div key={bucket.id} className="governance-bucket">
                      <div className="bucket-head">
                        <strong>{lang === 'en' && enBucket ? enBucket.title : bucket.title}</strong>
                        <span className="bucket-count">
                          {lang === 'en' ? `${bucket.count} SKUs fixed` : `纠偏 ${bucket.count} 件`}
                        </span>
                      </div>
                      <p className="bucket-rule">
                        {lang === 'en' && enBucket ? enBucket.rule : bucket.rule}
                      </p>
                      <div className="bucket-examples">
                        {bucket.examples?.slice(0, 4).map((ex) => {
                          const fromLabel = translateCategory(ex.from.split('>')[0]?.trim() || ex.from, lang)
                          const toLabel = translateCategory(ex.to.split(' > ')[0], lang)
                          return (
                            <button
                              key={ex.sku}
                              type="button"
                              className="bucket-example-chip"
                              onClick={() => onSelectSku?.(ex.sku)}
                              title={`${ex.name}\n${ex.from} → ${ex.to}`}
                            >
                              <span className="sku">{ex.sku}</span>
                              <span className="arrow">
                                {fromLabel} → {toLabel}
                              </span>
                              <span className="price">{formatPriceByLang(ex.price, lang)}</span>
                            </button>
                          )
                        })}
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
          </div>

          {/* 3. Title & Compliance Cleaning Audit */}
          <div className="governance-card cleaning-audit-block">
            <div className="cleaning-audit-head">
              <div>
                <h3>
                  {lang === 'en'
                    ? '3. 464-SKU Bilingual Title & Compliance Cleaning Audit'
                    : '3. 全店 464 件商品中英文标题与合规清洗对照（自动剔除铺货堆砌词与误导声明）'}
                </h3>
                <p className="muted">
                  {lang === 'en'
                    ? 'Stripped supplier spam (Hot Sale, Low Cost, muletto, transpallet), leaked supplier brand names, and unapproved warranty claims. Unverified "CE" keywords are flagged for owner confirmation rather than fabricated.'
                    : '自动去除阿里巴巴/跨境堆砌废词（Hot Sale、Low Cost、muletto 等）、剔除未定稿质保年限、将误挂外部供应商词替换为 ATS，并把标题里的 CE 字样全部标红提醒核实。'}
                </p>
              </div>
            </div>

            <div className="cleaning-summary-strip">
              <div className="cleaning-stat-box">
                <span>{lang === 'en' ? 'Cleaned Titles' : '规范化标题数'}</span>
                <strong>{cleaning.cleanedTitleCount || 0}</strong>
              </div>
              <div className="cleaning-stat-box">
                <span>{lang === 'en' ? 'Spam Stripped' : '去除营销废词'}</span>
                <strong>{cleaning.spamStrippedCount || 0}</strong>
              </div>
              <div className="cleaning-stat-box">
                <span>{lang === 'en' ? 'Warranty Stripped' : '去除未定质保'}</span>
                <strong>{cleaning.warrantyStrippedCount || 0}</strong>
              </div>
              <div className="cleaning-stat-box warn">
                <span>{lang === 'en' ? 'Unverified CE Flagged' : '标出待核实 CE'}</span>
                <strong>{cleaning.ceFlaggedCount || 0}</strong>
              </div>
              <div className="cleaning-stat-box">
                <span>{lang === 'en' ? 'Brand Sanitized' : '外部品牌纠偏'}</span>
                <strong>{cleaning.brandSanitizedCount || 0}</strong>
              </div>
            </div>

            {Array.isArray(cleaning.samples) && cleaning.samples.length > 0 && (
              <div className="cleaning-table-wrap">
                <table className="governance-table cleaning-audit-table">
                  <thead>
                    <tr>
                      <th>SKU</th>
                      <th>{lang === 'en' ? 'Raw Store Title (Original CSV)' : '店铺原标题（未清洗前）'}</th>
                      <th>{lang === 'en' ? 'Cleaned English Title' : '清洗后规范英文品名'}</th>
                      <th>{lang === 'en' ? 'Standardized Chinese Title' : '规范中文品名'}</th>
                      <th>{lang === 'en' ? 'Audit Actions' : '清洗动作标记'}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {cleaning.samples.map((row) => (
                      <tr key={row.sku}>
                        <td>
                          <button
                            type="button"
                            className="gov-cat-link mono"
                            onClick={() => onSelectSku?.(row.sku)}
                          >
                            <strong>{row.sku}</strong>
                          </button>
                        </td>
                        <td className="raw-title-cell">{row.rawName || row.rawTitle}</td>
                        <td><strong>{row.cleanNameEn}</strong></td>
                        <td>{row.cleanNameZh}</td>
                        <td>
                          <div className="cleaning-flag-list">
                            {(row.flags || []).map((flag) => {
                              const isCe = flag.includes('CE') || flag === 'flagged_unverified_ce'
                              return (
                                <span
                                  key={flag}
                                  className={isCe ? 'cleaning-flag warn' : 'cleaning-flag'}
                                >
                                  {lang === 'en'
                                    ? (FLAG_LABELS_EN[flag] || flag)
                                    : (FLAG_LABELS_ZH[flag] || flag)}
                                </span>
                              )
                            })}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  )
}

