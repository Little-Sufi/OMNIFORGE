/**
 * OMNIFORGE Desktop Bridge Service
 * Provides bidirectional IPC between React frontend and Tauri 2 Rust desktop runtime,
 * plus authenticated fetch helpers for the local sidecar or hosted FastAPI server.
 */

export interface DesktopInfo {
  appName: string
  version: string
  os: string
  arch: string
  isDesktop: boolean
  sidecarPort: number
  sidecarToken: string
}

export interface LocalAiStatus {
  ollamaDetected: boolean
  ollamaModels: string[]
  lmStudioDetected: boolean
  lmStudioModels: string[]
}

declare global {
  interface Window {
    __TAURI_INTERNALS__?: Record<string, unknown>
    __TAURI__?: {
      invoke: (cmd: string, args?: Record<string, unknown>) => Promise<unknown>
    }
  }
}

export class DesktopBridge {
  private static _cachedInfo: DesktopInfo | null = null

  /**
   * Checks whether the current frontend is executing inside the native Tauri 2 desktop wrapper.
   */
  static isNativeDesktop(): boolean {
    return typeof window !== 'undefined' && (!!window.__TAURI_INTERNALS__ || !!window.__TAURI__)
  }

  /**
   * Retrieves native desktop metadata and secure sidecar tokens.
   */
  static async getDesktopInfo(): Promise<DesktopInfo> {
    if (this._cachedInfo) return this._cachedInfo

    if (this.isNativeDesktop() && window.__TAURI__) {
      try {
        const info = (await window.__TAURI__.invoke('get_desktop_info')) as any
        this._cachedInfo = {
          appName: info.app_name || 'OMNIFORGE',
          version: info.version || '1.0.0',
          os: info.os || 'unknown',
          arch: info.arch || 'unknown',
          isDesktop: true,
          sidecarPort: info.sidecar_port || 8484,
          sidecarToken: info.sidecar_token || '',
        }
        return this._cachedInfo
      } catch (err) {
        console.warn('Failed to invoke get_desktop_info via Tauri IPC:', err)
      }
    }

    const params = typeof window !== 'undefined' ? new URLSearchParams(window.location.search) : null
    const qpToken = params?.get('sidecarToken')
    const qpPort = Number(params?.get('sidecarPort') || '0')
    if (qpToken && typeof sessionStorage !== 'undefined') {
      sessionStorage.setItem('omniforge_sidecar_token', qpToken)
    }
    if (Number.isFinite(qpPort) && qpPort > 0 && typeof sessionStorage !== 'undefined') {
      sessionStorage.setItem('omniforge_sidecar_port', String(qpPort))
    }

    const storedToken =
      (typeof sessionStorage !== 'undefined' ? sessionStorage.getItem('omniforge_sidecar_token') : null) ||
      (typeof localStorage !== 'undefined' ? localStorage.getItem('omniforge_sidecar_token') : null)
    const storedPort =
      Number(typeof sessionStorage !== 'undefined' ? sessionStorage.getItem('omniforge_sidecar_port') || '0' : '0') ||
      (typeof localStorage !== 'undefined' ? Number(localStorage.getItem('omniforge_sidecar_port') || '8484') : 8484)

    this._cachedInfo = {
      appName: 'OMNIFORGE Studio',
      version: '1.0.1',
      os: typeof navigator !== 'undefined' && navigator.userAgent.includes('Windows') ? 'windows' : 'linux',
      arch: 'x64',
      isDesktop: false,
      sidecarPort: Number.isFinite(storedPort) && storedPort > 0 ? storedPort : 8484,
      sidecarToken: storedToken || 'web-dev-preview-token',
    }
    return this._cachedInfo
  }

  static clearCache(): void {
    this._cachedInfo = null
  }

  /**
   * Resolves sidecar base URL (loopback in desktop/dev/SPA launcher, or current origin if served from FastAPI cloud server).
   */
  static async getSidecarBaseUrl(): Promise<{ baseUrl: string; token: string }> {
    const info = await this.getDesktopInfo()
    const isStaticDevPort =
      typeof window !== 'undefined' &&
      ['3000', '5173', '5174', '1420'].includes(window.location.port)
    const isGitHubPages =
      typeof window !== 'undefined' && window.location.hostname.endsWith('github.io')
    const useSameOrigin =
      !info.isDesktop &&
      !isGitHubPages &&
      typeof window !== 'undefined' &&
      window.location.protocol.startsWith('http') &&
      !isStaticDevPort

    const baseUrl = useSameOrigin ? window.location.origin : `http://127.0.0.1:${info.sidecarPort || 8484}`
    return { baseUrl, token: info.sidecarToken || 'web-dev-preview-token' }
  }

  /**
   * Authenticated fetch against OMNIFORGE Sidecar / Server API.
   */
  static async sidecarFetch(path: string, init: RequestInit = {}): Promise<Response> {
    const { baseUrl, token } = await this.getSidecarBaseUrl()
    const headers = new Headers(init.headers || {})
    if (!headers.has('X-Omniforge-Token')) {
      headers.set('X-Omniforge-Token', token)
    }
    if (init.body && !headers.has('Content-Type')) {
      headers.set('Content-Type', 'application/json')
    }
    const cleanPath = path.startsWith('/') ? path : `/${path}`
    return fetch(`${baseUrl}${cleanPath}`, { ...init, headers })
  }

  /**
   * Opens native OS folder picker dialog in Tauri 2 or via Sidecar OS dialog fallback.
   */
  static async pickWorkspaceFolder(): Promise<string | null> {
    if (this.isNativeDesktop() && window.__TAURI__) {
      try {
        const selected = (await window.__TAURI__.invoke('pick_workspace_folder')) as string | null
        if (selected) return selected
      } catch (err) {
        console.warn('Tauri folder dialog failed:', err)
      }
    }
    try {
      const res = await this.sidecarFetch('/api/workspace/browse', { method: 'POST', body: '{}' })
      if (res.ok) {
        const data = await res.json()
        if (data?.path) return String(data.path)
      }
    } catch (err) {
      console.warn('Sidecar folder browse failed:', err)
    }
    return null
  }

  /**
   * Discovers local AI services (Ollama and LM Studio) on host machine.
   */
  static async detectLocalAi(): Promise<LocalAiStatus> {
    if (this.isNativeDesktop() && window.__TAURI__) {
      try {
        const status = (await window.__TAURI__.invoke('detect_local_ai')) as any
        return {
          ollamaDetected: status.ollama_detected || false,
          ollamaModels: status.ollama_models || [],
          lmStudioDetected: status.lm_studio_detected || false,
          lmStudioModels: status.lm_studio_models || [],
        }
      } catch (err) {
        console.warn('Tauri detect_local_ai failed, trying sidecar fallback:', err)
      }
    }

    try {
      const res = await this.sidecarFetch('/api/local-ai')
      if (res.ok) {
        const data = await res.json()
        return {
          ollamaDetected: Boolean(data.ollama?.is_running),
          ollamaModels: data.ollama?.models || [],
          lmStudioDetected: Boolean(data.lm_studio?.is_running),
          lmStudioModels: data.lm_studio?.models || [],
        }
      }
    } catch {
      // fall through
    }

    return {
      ollamaDetected: false,
      ollamaModels: [],
      lmStudioDetected: false,
      lmStudioModels: [],
    }
  }

  /**
   * Sends a native operating system notification.
   */
  static async sendNotification(title: string, body: string): Promise<void> {
    if (this.isNativeDesktop() && window.__TAURI__) {
      try {
        await window.__TAURI__.invoke('send_notification', { title, body })
        return
      } catch (err) {
        console.warn('Tauri notification error:', err)
      }
    }

    if (typeof window !== 'undefined' && 'Notification' in window && Notification.permission === 'granted') {
      new Notification(title, { body })
    }
  }
}
