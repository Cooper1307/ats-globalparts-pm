import { useEffect, useState } from 'react'

export function OfflineIndicator({ lang = 'zh' }) {
  const [isOnline, setIsOnline] = useState(
    typeof navigator !== 'undefined' ? navigator.onLine : true,
  )

  useEffect(() => {
    const onOnline = () => setIsOnline(true)
    const onOffline = () => setIsOnline(false)
    window.addEventListener('online', onOnline)
    window.addEventListener('offline', onOffline)
    return () => {
      window.removeEventListener('online', onOnline)
      window.removeEventListener('offline', onOffline)
    }
  }, [])

  if (isOnline) return null

  return (
    <div className="offline-banner" role="status">
      {lang === 'zh'
        ? '当前处于离线模式 — 正在使用已缓存的商品目录数据'
        : 'Offline Mode — Viewing cached catalog data'}
    </div>
  )
}

export default function PWAInstallButton({ lang = 'zh' }) {
  const [deferredPrompt, setDeferredPrompt] = useState(null)
  const [isInstalled, setIsInstalled] = useState(false)
  const [showGuide, setShowGuide] = useState(false)
  const [inEmbeddedFrame, setInEmbeddedFrame] = useState(false)

  useEffect(() => {
    try {
      setInEmbeddedFrame(window.self !== window.top)
    } catch {
      setInEmbeddedFrame(true)
    }

    const standalone =
      window.matchMedia('(display-mode: standalone)').matches ||
      window.navigator.standalone === true
    setIsInstalled(standalone)

    const onBeforeInstallPrompt = (event) => {
      event.preventDefault()
      setDeferredPrompt(event)
    }
    const onAppInstalled = () => {
      setIsInstalled(true)
      setDeferredPrompt(null)
    }

    window.addEventListener('beforeinstallprompt', onBeforeInstallPrompt)
    window.addEventListener('appinstalled', onAppInstalled)
    return () => {
      window.removeEventListener('beforeinstallprompt', onBeforeInstallPrompt)
      window.removeEventListener('appinstalled', onAppInstalled)
    }
  }, [])

  if (isInstalled) return null

  const handleInstallClick = async () => {
    if (deferredPrompt) {
      await deferredPrompt.prompt()
      const choice = await deferredPrompt.userChoice
      if (choice?.outcome === 'accepted') {
        setIsInstalled(true)
        setDeferredPrompt(null)
      }
      return
    }
    setShowGuide(true)
  }

  const standaloneUrl = typeof window !== 'undefined' ? window.location.origin : '/'

  return (
    <>
      <button
        type="button"
        className="pwa-install-btn"
        onClick={handleInstallClick}
      >
        {lang === 'zh' ? '安装手机/桌面端 App' : 'Install App'}
      </button>

      {showGuide && (
        <div className="drawer-backdrop" onMouseDown={() => setShowGuide(false)}>
          <div
            className="pwa-modal"
            role="dialog"
            aria-modal="true"
            aria-label={lang === 'zh' ? '安装 ATS 配件查询 App' : 'Install ATS Parts App'}
            onMouseDown={(e) => e.stopPropagation()}
          >
            <div className="drawer-head">
              <div>
                <span className="eyebrow">PWA App</span>
                <h2>{lang === 'zh' ? '添加到手机桌面 / 电脑应用' : 'Add to Home Screen'}</h2>
              </div>
              <button
                type="button"
                className="close-button"
                onClick={() => setShowGuide(false)}
                aria-label={lang === 'zh' ? '关闭安装指引' : 'Close guide'}
              >
                ×
              </button>
            </div>
            <div className="pwa-modal-body">
              {inEmbeddedFrame && (
                <div className="pwa-iframe-note">
                  <strong>
                    {lang === 'zh'
                      ? '为什么现在点安装只显示文字引导？'
                      : 'Why does the browser not pop up one-click install here?'}
                  </strong>
                  <p>
                    {lang === 'zh'
                      ? '当前页面运行在 AI Studio 嵌入式预览框里，Chrome / Edge 浏览器出于安全机制禁止在嵌套窗口内触发应用安装。请先点击下方按钮在独立浏览器标签页打开，再点击「安装」图标即可。'
                      : 'You are viewing this app inside an embedded preview frame. Browsers block one-click PWA installation inside iframes — open the standalone URL in a new browser tab first.'}
                  </p>
                </div>
              )}

              <p>
                {lang === 'zh'
                  ? '在独立浏览器标签页打开后，无需去应用商店下载，按以下两步即可装到手机或电脑桌面：'
                  : 'Once opened in a standalone browser tab, install ATS Global Parts in two steps:'}
              </p>
              <ol>
                <li>
                  {lang === 'zh'
                    ? 'iPhone / iPad (Safari)：点击底部「分享」图标 → 选择「添加到主屏幕 (Add to Home Screen)」。'
                    : 'iPhone / iPad (Safari): Tap the Share icon → Select "Add to Home Screen".'}
                </li>
                <li>
                  {lang === 'zh'
                    ? 'Android / Chrome / Edge：点击浏览器地址栏右侧「安装应用」图标或右上角菜单「安装应用」。'
                    : 'Android / Chrome / Edge: Click the "Install" icon in the address bar or browser menu "Install app".'}
                </li>
              </ol>

              <div className="pwa-modal-actions">
                {inEmbeddedFrame && (
                  <a
                    className="pwa-open-tab-link"
                    href={standaloneUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={() => setShowGuide(false)}
                  >
                    {lang === 'zh' ? '在独立新标签页打开 ↗' : 'Open Standalone Tab ↗'}
                  </a>
                )}
                <button
                  type="button"
                  className="ask-submit-btn"
                  onClick={() => setShowGuide(false)}
                >
                  {lang === 'zh' ? '知道了' : 'Got it'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
