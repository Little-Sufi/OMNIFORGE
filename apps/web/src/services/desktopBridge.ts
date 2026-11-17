/**
 * OMNIFORGE Desktop Bridge Service
 * Provides bidirectional IPC between React frontend and Tauri 2 Rust desktop runtime.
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
    if (this.isNativeDesktop() && window.__TAURI__) {
      try {
        const info = (await window.__TAURI__.invoke('get_desktop_info')) as any
        return {
          appName: info.app_name || 'OMNIFORGE',
          version: info.version || '1.0.0',
          os: info.os || 'unknown',
          arch: info.arch || 'unknown',
          isDesktop: true,
          sidecarPort: info.sidecar_port || 8484,
          sidecarToken: info.sidecar_token || '',
        }
      } catch (err) {
        console.warn('Failed to invoke get_desktop_info via Tauri IPC:', err)
      }
    }

    // Web / browser preview fallback
    return {
      appName: 'OMNIFORGE Studio',
      version: '1.0.0',
      os: navigator.userAgent.includes('Windows') ? 'windows' : 'linux',
      arch: 'x64',
      isDesktop: false,
      sidecarPort: 8484,
      sidecarToken: 'web-dev-preview-token',
    }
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
        console.warn('Tauri detect_local_ai failed, trying loopback fallback:', err)
      }
    }

    // Direct loopback probe fallback
    let ollamaDetected = false
    let ollamaModels: string[] = []
    try {
      const res = await fetch('http://127.0.0.1:11434/api/tags', { signal: AbortSignal.timeout(1000) })
      if (res.ok) {
        const data = await res.json()
        ollamaDetected = true
        ollamaModels = (data.models || []).map((m: any) => m.name)
      }
    } catch {
      // not running
    }

    let lmStudioDetected = false
    let lmStudioModels: string[] = []
    try {
      const res = await fetch('http://127.0.0.1:1234/v1/models', { signal: AbortSignal.timeout(1000) })
      if (res.ok) {
        const data = await res.json()
        lmStudioDetected = true
        lmStudioModels = (data.data || []).map((m: any) => m.id)
      }
    } catch {
      // not running
    }

    return {
      ollamaDetected,
      ollamaModels,
      lmStudioDetected,
      lmStudioModels,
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

    // Browser Notification API fallback
    if ('Notification' in window && Notification.permission === 'granted') {
      new Notification(title, { body })
    }
  }
}
