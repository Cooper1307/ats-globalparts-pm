/**
 * ATS 官方品牌标志组件
 * 直接采用站长上传的《公司logo图/公司logo图.png》原图裁切生成：
 * - variant="navy"：页头白底使用深蓝透明底原图 (/ats-logo-navy.png)
 * - variant="white"：页脚深蓝底使用纯白透明底原图 (/ats-logo-white.png，与 tools/make_white_logo.py 规则完全一致)
 */
export default function AtsLogo({ variant = 'navy', className = '', height = 42 }) {
  // 静态嵌入到 /assistant/ 子目录时绝对根路径会找不到 logo，用 import.meta.env.BASE_URL 自动适配
  const src = `${import.meta.env.BASE_URL}${variant === 'white' ? 'ats-logo-white.png' : 'ats-logo-navy.png'}`

  return (
    <img
      src={src}
      alt="ATS INTERNATIONAL TRADING"
      className={`ats-brand-logo ${className}`.trim()}
      style={{ height: `${height}px`, width: 'auto' }}
      loading="eager"
      decoding="async"
    />
  )
}
