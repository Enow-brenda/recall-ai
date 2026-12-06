import { api } from '../api/client'
import { PushSubscribeDto, PushUnsubscribeDto } from '../api/dto/pushDto'
import type { PushStatusDto } from '../api/dto/pushDto'

/** Why push cannot be switched on in this browser, if it cannot. */
export type PushBlocker = 'unsupported' | 'ios-browser' | 'denied' | null

const isIos = () => /iphone|ipad|ipod/i.test(navigator.userAgent)
const isStandalone = () => window.matchMedia('(display-mode: standalone)').matches

export function pushBlocker(): PushBlocker {
  // iPhone and iPad only allow push in the installed app.
  if (isIos() && !isStandalone()) return 'ios-browser'
  if (!('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window)) return 'unsupported'
  if (Notification.permission === 'denied') return 'denied'
  return null
}

/** The push subscription of this browser or app, if it has one. */
export async function currentSubscription(): Promise<PushSubscription | null> {
  if (pushBlocker() === 'unsupported') return null
  const registration = await navigator.serviceWorker.getRegistration()
  return (await registration?.pushManager.getSubscription()) ?? null
}

/** Asks permission, subscribes this device and tells the server. Throws when refused or unavailable. */
export async function enablePush(status: PushStatusDto): Promise<PushStatusDto> {
  if (!status.publicKey) throw new Error('Push is not set up on the server')
  const permission = await Notification.requestPermission()
  if (permission !== 'granted') throw new Error('Notifications were not allowed')
  const registration = await navigator.serviceWorker.register('/sw.js')
  await navigator.serviceWorker.ready
  const subscription =
    (await registration.pushManager.getSubscription()) ??
    (await registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: base64UrlToBytes(status.publicKey) }))
  return api.push.subscribe(PushSubscribeDto.fromSubscription(subscription))
}

export async function disablePush(): Promise<PushStatusDto> {
  const subscription = await currentSubscription()
  if (!subscription) return api.push.status()
  const endpoint = subscription.endpoint
  await subscription.unsubscribe()
  return api.push.unsubscribe(new PushUnsubscribeDto(endpoint))
}

function base64UrlToBytes(value: string): Uint8Array<ArrayBuffer> {
  const base64 = (value + '='.repeat((4 - (value.length % 4)) % 4)).replace(/-/g, '+').replace(/_/g, '/')
  const raw = atob(base64)
  const bytes = new Uint8Array(new ArrayBuffer(raw.length))
  for (let index = 0; index < raw.length; index++) bytes[index] = raw.charCodeAt(index)
  return bytes
}
