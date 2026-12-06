import { useEffect, useState } from 'react'

/** Chrome, Edge and Android's install prompt (not in TypeScript's DOM types yet). */
interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>
}

/** How the app can be installed here: the browser's own prompt, or steps the user follows. */
export type InstallMethod = 'prompt' | 'ios' | 'manual'

let deferredPrompt: BeforeInstallPromptEvent | null = null
const listeners = new Set<() => void>()
const notify = () => listeners.forEach((listener) => listener())

const isStandalone = () =>
  window.matchMedia('(display-mode: standalone)').matches ||
  (navigator as Navigator & { standalone?: boolean }).standalone === true

const isIos = () => /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)

/** Call once at startup: keeps the install prompt the browser offers, and registers the service worker. */
export function setUpInstallableApp(): void {
  window.addEventListener('beforeinstallprompt', (event) => {
    event.preventDefault() // shown from our own button instead
    deferredPrompt = event as BeforeInstallPromptEvent
    notify()
  })
  window.addEventListener('appinstalled', () => {
    deferredPrompt = null
    notify()
  })
  if (import.meta.env.PROD && 'serviceWorker' in navigator) {
    window.addEventListener('load', () => {
      navigator.serviceWorker.register('/sw.js').catch(() => undefined)
    })
  }
}

export function useInstallApp() {
  const [, setVersion] = useState(0)
  useEffect(() => {
    const listener = () => setVersion((version) => version + 1)
    listeners.add(listener)
    return () => {
      listeners.delete(listener)
    }
  }, [])

  const installed = isStandalone()
  const method: InstallMethod = deferredPrompt ? 'prompt' : isIos() ? 'ios' : 'manual'

  /** True when the app was installed; false when the user must follow the steps (or said no). */
  const install = async (): Promise<boolean> => {
    if (!deferredPrompt) return false
    const promptEvent = deferredPrompt
    await promptEvent.prompt()
    const { outcome } = await promptEvent.userChoice
    deferredPrompt = null
    notify()
    return outcome === 'accepted'
  }

  return { installed, method, install }
}
