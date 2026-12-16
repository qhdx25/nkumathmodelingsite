const PORTAL_HOME = '/admin/'

export function installPortalNavigation() {
  const onClick = (event) => {
    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    ) {
      return
    }
    const anchor = event.target.closest?.('a[href]')
    if (!anchor) return

    const url = new URL(anchor.href, window.location.href)
    const path = url.pathname.replace(/\/+$/, '') || '/'
    if (
      url.origin !== window.location.origin ||
      (path !== '/admin' && !path.startsWith('/admin/'))
    ) {
      return
    }

    // 官网与线上 OA 是两个独立的前端应用，必须整页跳转而不是交给官网路由。
    event.preventDefault()
    event.stopPropagation()
    window.location.assign(path === '/admin' ? PORTAL_HOME : url.href)
  }

  document.addEventListener('click', onClick, true)
  return () => document.removeEventListener('click', onClick, true)
}
