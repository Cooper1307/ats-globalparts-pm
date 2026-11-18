import {
  CATEGORY_SHOWCASE,
  OFFICIAL_CONTACT,
  VEHICLE_SHOWCASE,
  translateCategory,
  translateVehicle,
} from '../config/siteConfig.js'

export function VehicleAndCategoryShowcase({
  meta,
  activeVehicle,
  activeCategory,
  lang = 'zh',
  onSelectVehicle,
  onSelectCategory,
}) {
  const getVehicleMeta = (key) =>
    meta?.vehicles?.find((v) => v.name === key) || { count: 0, sampleImage: '' }

  const getCategoryMeta = (key) =>
    meta?.categories?.find((c) => c.name === key) || { count: 0, sampleImage: '' }

  return (
    <section
      className="showcase-section"
      id="vehicle-entry"
      aria-label={lang === 'en' ? 'Browse by part and vehicle' : '按部位与车型浏览'}
    >
      <div className="showcase-block" id="category-entry">
        <div className="showcase-head swiss-section-head">
          <div className="swiss-head-left">
            <span className="swiss-section-num" aria-hidden="true">01</span>
            <div>
              <h2>{lang === 'en' ? 'Browse by Part' : '按配件部位找件'}</h2>
              <p className="showcase-hint">
                {lang === 'en'
                  ? 'Select a functional group to filter the catalogue, or send us a photo of your worn part.'
                  : '选择配件部位快速定位；若手头只有旧件实物照片或铭牌，可直接联系客服核对。'}
              </p>
            </div>
          </div>
          {activeCategory && (
            <button
              type="button"
              className="showcase-clear-btn"
              onClick={() => onSelectCategory('')}
            >
              {lang === 'en'
                ? `Selected: ${translateCategory(activeCategory, 'en')} · Show all`
                : `当前：${activeCategory} · 显示全部`}
            </button>
          )}
        </div>

        <div className="category-card-grid swiss-tile-grid">
          {CATEGORY_SHOWCASE.map((item, idx) => {
            const { count, sampleImage } = getCategoryMeta(item.key)
            const imgSrc = item.sampleImage || sampleImage
            const isActive = activeCategory === item.key
            const tileIndex = String(idx + 1).padStart(2, '0')
            return (
              <button
                key={item.key}
                type="button"
                className={isActive ? 'showcase-visual-card active' : 'showcase-visual-card'}
                onClick={() => onSelectCategory(isActive ? '' : item.key)}
              >
                <div className="showcase-card-top">
                  <span className="showcase-card-index">{tileIndex}</span>
                </div>
                <div className="showcase-card-thumb">
                  {imgSrc ? (
                    <img
                      src={imgSrc}
                      alt={lang === 'en' ? item.titleEn : item.titleCn}
                      loading="lazy"
                      referrerPolicy="no-referrer"
                    />
                  ) : (
                    <span className="showcase-thumb-placeholder">ATS</span>
                  )}
                </div>
                <div className="showcase-card-body">
                  <strong>{lang === 'en' ? item.titleEn : item.titleCn}</strong>
                  <span className="showcase-card-link">
                    <span>{lang === 'en' ? `${count} SKU` : `${count} 件商品`}</span>
                    <span className="showcase-card-arrow" aria-hidden="true">→</span>
                  </span>
                </div>
              </button>
            )
          })}
        </div>
      </div>

      <div className="showcase-block">
        <div className="showcase-head swiss-section-head">
          <div className="swiss-head-left">
            <span className="swiss-section-num" aria-hidden="true">02</span>
            <div>
              <h2>{lang === 'en' ? 'Browse by Vehicle' : '按适用车型找件'}</h2>
            </div>
          </div>
          {activeVehicle && (
            <button
              type="button"
              className="showcase-clear-btn"
              onClick={() => onSelectVehicle('')}
            >
              {lang === 'en'
                ? `Selected: ${translateVehicle(activeVehicle, 'en')} · Show all`
                : `当前：${activeVehicle} · 显示全部`}
            </button>
          )}
        </div>

        <div className="vehicle-card-grid swiss-tile-grid">
          {VEHICLE_SHOWCASE.map((item, idx) => {
            const { count, sampleImage } = getVehicleMeta(item.key)
            const imgSrc = item.sampleImage || sampleImage
            const isActive = activeVehicle === item.key
            const tileIndex = String(idx + 1).padStart(2, '0')
            // B2 车型 mono 编码（对标参考站品牌标带的专业识别感；key 为中文品类名）
            const VEHICLE_CODES = {
              搬运车: 'PT-M',
              电动托盘车: 'PT-E',
              电动堆高车: 'ST-E',
              高空作业车: 'LT-A',
              叉车: 'CF',
            }
            const vehicleCode = VEHICLE_CODES[item.key] || `V${idx + 1}`
            return (
              <button
                key={item.key}
                type="button"
                className={isActive ? 'showcase-visual-card active' : 'showcase-visual-card'}
                onClick={() => onSelectVehicle(isActive ? '' : item.key)}
              >
                <div className="showcase-card-top">
                  <span className="showcase-card-index">{tileIndex}</span>
                  <span className="showcase-vehicle-code">{vehicleCode}</span>
                </div>
                <div className="showcase-card-thumb">
                  {imgSrc ? (
                    <img
                      src={imgSrc}
                      alt={lang === 'en' ? item.titleEn : item.titleCn}
                      loading="lazy"
                      referrerPolicy="no-referrer"
                    />
                  ) : (
                    <span className="showcase-thumb-placeholder">ATS</span>
                  )}
                </div>
                <div className="showcase-card-body">
                  <strong>{lang === 'en' ? item.titleEn : item.titleCn}</strong>
                  <span className="showcase-card-link">
                    <span>{lang === 'en' ? `${count} SKU` : `${count} 件商品`}</span>
                    <span className="showcase-card-arrow" aria-hidden="true">→</span>
                  </span>
                </div>
              </button>
            )
          })}
        </div>
      </div>
    </section>
  )
}

export function AboutContactSection({ lang = 'zh', onOpenBasket }) {
  return (
    <section
      className="how-to-order-section"
      id="about-contact"
      aria-label={lang === 'en' ? 'How to order and contact' : '订购说明与联系方式'}
    >
      <div className="how-to-order-block">
        <div className="swiss-head-left swiss-head-compact">
          <span className="swiss-section-num" aria-hidden="true">05</span>
          <h2>{lang === 'en' ? 'How to Order' : '如何询价与订购'}</h2>
        </div>
        {lang === 'en' ? (
          <ol className="how-to-order-steps">
            <li>
              <strong>Select & Collect SKUs</strong> — Browse by part, vehicle, or part number, and add items to your Quote List via <strong>Request Quote</strong>.
            </li>
            <li>
              <strong>Confirm Quantity & Destination</strong> — Send us the part numbers, quantities, and shipping destination; we verify stock, pricing, and lead time.
            </li>
            <li>
              <strong>Fitment Check via Photo</strong> — Unsure which part fits? Email or WhatsApp a photo or nameplate of the existing component for manual verification before quoting.
            </li>
          </ol>
        ) : (
          <ol className="how-to-order-steps">
            <li>
              <strong>选件加入询价单</strong> — 点击商品卡片上的「加入询价」或进入详情页选定数量，汇总多个货号。
            </li>
            <li>
              <strong>发送件号与目的地</strong> — 提交货号（SKU）、采购数量与收货国家/城市，客服核实库存、实时单价与交期后正式报价。
            </li>
            <li>
              <strong>旧件拍照核对适配</strong> — 拿不准型号时，直接将旧件照片、测量尺寸或整车铭牌发至邮箱或 WhatsApp，确认无误后再报价。
            </li>
          </ol>
        )}
      </div>

      {/* B5 三栏服务卡（对标参考站 Online Q&A / Sales Service / Multi-Location，陈述句口径） */}
      <div className="service-trio">
        <div className="service-card">
          <span className="service-num" aria-hidden="true">S1</span>
          <h3>{lang === 'en' ? 'Bilingual Support' : '双语支持'}</h3>
          <p>
            {lang === 'en'
              ? 'Catalog and quotation in English or Chinese — reply in whichever language you write in.'
              : '目录与报价单均提供中英文版本——用哪种语言来询价，就用哪种语言回复。'}
          </p>
        </div>
        <div className="service-card">
          <span className="service-num" aria-hidden="true">S2</span>
          <h3>{lang === 'en' ? 'Fitment Verification' : '适配核对'}</h3>
          <p>
            {lang === 'en'
              ? 'Send a photo of the old part or its nameplate; we verify the match against the catalogue before quoting.'
              : '发来旧件照片或铭牌照片，报价前先对照目录核实适配。'}
          </p>
        </div>
        <div className="service-card">
          <span className="service-num" aria-hidden="true">S3</span>
          <h3>{lang === 'en' ? 'Warehouse in Wuhan' : '武汉现货仓'}</h3>
          <p>
            {lang === 'en'
              ? 'Listed items are stocked and dispatched from our Wuhan warehouse.'
              : '在售商品由武汉仓库备货发运。'}
          </p>
        </div>
      </div>

      {/* B7 物流方式文字带（不做第三方 logo 墙，避免商标合规风险） */}
      <p className="shipping-line">
        {lang === 'en'
          ? 'Shipping via DHL / FedEx / SF Express / sea freight — quoted per order by destination.'
          : '运输方式：DHL / FedEx / 顺丰国际 / 海运——按目的地逐单报价。'}
      </p>

      <div className="contact-plain-block">
        <div className="swiss-head-left swiss-head-compact">
          <span className="swiss-section-num" aria-hidden="true">06</span>
          <h2>{lang === 'en' ? 'Direct Contact' : '联系我们'}</h2>
        </div>
        <dl className="swiss-contact-ledger">
          <div>
            <dt>Email</dt>
            <dd>
              <a href={`mailto:${OFFICIAL_CONTACT.email}`}>{OFFICIAL_CONTACT.email}</a>
            </dd>
          </div>
          <div>
            <dt>WhatsApp</dt>
            <dd>
              <a
                href={`https://wa.me/${OFFICIAL_CONTACT.whatsappNumber}`}
                target="_blank"
                rel="noopener noreferrer"
              >
                {OFFICIAL_CONTACT.whatsappDisplay}
              </a>
            </dd>
          </div>
          <div>
            <dt>{lang === 'en' ? 'Location' : '公司地址'}</dt>
            <dd>Wuhan, Hubei, P.R.China</dd>
          </div>
        </dl>

        <div className="contact-plain-actions">
          <a
            className="inquiry-btn whatsapp"
            href={`https://wa.me/${OFFICIAL_CONTACT.whatsappNumber}`}
            target="_blank"
            rel="noopener noreferrer"
          >
            <span>{lang === 'en' ? 'Message on WhatsApp' : 'WhatsApp 在线咨询'}</span>
            <small>{OFFICIAL_CONTACT.whatsappDisplay}</small>
          </a>
          <button
            type="button"
            className="inquiry-btn email"
            onClick={onOpenBasket}
          >
            <span>{lang === 'en' ? 'Open Quote List' : '打开批量询价单'}</span>
            <small>{lang === 'en' ? 'Send multiple part numbers' : '多件货号合并发送'}</small>
          </button>
        </div>
      </div>
    </section>
  )
}
