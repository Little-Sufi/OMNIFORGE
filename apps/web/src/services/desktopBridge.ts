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

export interface AppUpdateInfo {
  currentVersion: string
  latestVersion: string
  updateAvailable: boolean
  canInstallInApp: boolean
  releaseUrl: string
  releaseNotes: string
  publishedAt: string
}

declare global {
  interface Window {
    __TAURI_INTERNALS__?: {
      invoke?: (cmd: string, args?: Record<string, unknown>) => Promise<unknown>
      [key: string]: unknown
    }
    __TAURI__?: {
      invoke?: (cmd: string, args?: Record<string, unknown>) => Promise<unknown>
      core?: {
        invoke: (cmd: string, args?: Record<string, unknown>) => Promise<unknown>
      }
    }
  }
}

export class DesktopBridge {
  private static _cachedInfo: DesktopInfo | null = null

  private static async invokeTauri<T = unknown>(cmd: string, args?: Record<string, unknown>): Promise<T> {
    const invoker =
      window.__TAURI__?.invoke ||
      window.__TAURI__?.core?.invoke ||
      window.__TAURI_INTERNALS__?.invoke
    if (!invoker) {
      throw new Error('Tauri invoke bridge unavailable')
    }
    return (await invoker(cmd, args)) as T
  }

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

    if (this.isNativeDesktop()) {
      try {
        const info = await this.invokeTauri<any>('get_desktop_info')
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

    const storedToken = typeof localStorage !== 'undefined' ? localStorage.getItem('omniforge_sidecar_token') : null
    const storedPort = typeof localStorage !== 'undefined' ? Number(localStorage.getItem('omniforge_sidecar_port') || '8484') : 8484

    this._cachedInfo = {
      appName: 'OMNIFORGE Studio',
      version: '1.0.0',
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
   * Resolves sidecar base URL (loopback in desktop/dev, or current origin if served from FastAPI cloud server).
   */
  static async getSidecarBaseUrl(): Promise<{ baseUrl: string; token: string }> {
    const info = await this.getDesktopInfo()
    const isViteDevPort =
      typeof window !== 'undefined' &&
      ['5173', '5174', '1420'].includes(window.location.port)
    const useSameOrigin =
      !info.isDesktop &&
      typeof window !== 'undefined' &&
      window.location.protocol.startsWith('http') &&
      !isViteDevPort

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
   * Opens native OS folder picker dialog in Tauri 2 (returns selected folder path or null).
   */
  static async pickWorkspaceFolder(): Promise<string | null> {
    if (this.isNativeDesktop()) {
      try {
        const selected = await this.invokeTauri<string | null>('pick_workspace_folder')
        return selected || null
      } catch (err) {
        console.warn('Tauri folder dialog failed:', err)
      }
    }
    return null
  }

  /**
   * Discovers local AI services (Ollama and LM Studio) on host machine.
   */
  static async detectLocalAi(): Promise<LocalAiStatus> {
    if (this.isNativeDesktop()) {
      try {
        const status = await this.invokeTauri<any>('detect_local_ai')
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
    if (this.isNativeDesktop()) {
      try {
        await this.invokeTauri('send_notification', { title, body })
        return
      } catch (err) {
        console.warn('Tauri notification error:', err)
      }
    }

    if (typeof window !== 'undefined' && 'Notification' in window && Notification.permission === 'granted') {
      new Notification(title, { body })
    }
  }

  /**
   * Controls the native borderless desktop window (minimize, maximize, close, drag).
   */
  static async windowControl(action: 'minimize' | 'maximize' | 'close' | 'drag'): Promise<void> {
    if (this.isNativeDesktop()) {
      try {
        await this.invokeTauri('window_control', { action })
      } catch {
        // Ignore if running in browser preview
      }
    }
  }

  /**
   * Checks for new OMNIFORGE releases via Tauri updater or GitHub Releases API.
   */
  static async checkForUpdates(): Promise<AppUpdateInfo | null> {
    if (this.isNativeDesktop()) {
      try {
        const res = await this.invokeTauri<{
          current_version: string
          latest_version: string
          update_available: boolean
          can_install_in_app: boolean
          release_url: string
          release_notes: string
          published_at: string
        }>('check_app_update')
        return {
          currentVersion: res.current_version,
          latestVersion: res.latest_version,
          updateAvailable: res.update_available,
          canInstallInApp: res.can_install_in_app,
          releaseUrl: res.release_url,
          releaseNotes: res.release_notes,
          publishedAt: res.published_at,
        }
      } catch (err) {
        console.warn('Tauri check_app_update failed:', err)
      }
    }

    try {
      const info = await this.getDesktopInfo()
      const res = await fetch('https://api.github.com/repos/Little-Sufi/OMNIFORGE/releases/latest', {
        headers: { Accept: 'application/vnd.github+json' },
      })
      if (!res.ok) return null
      const data = await res.json()
      const latest = String(data.tag_name || info.version).replace(/^v/, '')
      const toTuple = (v: string) =>
        v
          .replace(/^v/, '')
          .split('-')[0]
          .split('.')
          .map(n => parseInt(n, 10) || 0)
      const [a1 = 0, a2 = 0, a3 = 0] = toTuple(latest)
      const [b1 = 0, b2 = 0, b3 = 0] = toTuple(info.version)
      const newer = a1 > b1 || (a1 === b1 && (a2 > b2 || (a2 === b2 && a3 > b3)))
      return {
        currentVersion: info.version,
        latestVersion: latest,
        updateAvailable: newer,
        canInstallInApp: false,
        releaseUrl: data.html_url || 'https://github.com/Little-Sufi/OMNIFORGE/releases/latest',
        releaseNotes: data.body || '',
        publishedAt: data.published_at || '',
      }
    } catch {
      return null
    }
  }

  /**
   * Downloads and installs a signed in-app update via Tauri 2 updater, then restarts.
   */
  static async installUpdate(): Promise<string> {
    if (this.isNativeDesktop()) {
      return await this.invokeTauri<string>('install_app_update')
    }
    return 'In-app installation is only available in the signed desktop app.'
  }
}
