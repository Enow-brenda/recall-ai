import { JsonReader } from '../json'

export class PushStatusDto {
  /** The server has push keys. */
  readonly available: boolean
  /** VAPID key for PushManager.subscribe. */
  readonly publicKey: string | null
  /** How many of the user's browsers and apps get pushes. */
  readonly devices: number

  constructor(available: boolean, publicKey: string | null, devices: number) {
    this.available = available
    this.publicKey = publicKey
    this.devices = devices
  }

  static fromJson(json: unknown, path = '$'): PushStatusDto {
    const r = new JsonReader(json, path)
    return new PushStatusDto(r.boolean('available'), r.optionalString('public_key'), r.number('devices'))
  }
}

/** This device's push subscription, from PushSubscription.toJSON(). */
export class PushSubscribeDto {
  readonly endpoint: string
  readonly p256dh: string
  readonly auth: string

  constructor(endpoint: string, p256dh: string, auth: string) {
    this.endpoint = endpoint
    this.p256dh = p256dh
    this.auth = auth
  }

  static fromSubscription(subscription: PushSubscription): PushSubscribeDto {
    const json = subscription.toJSON()
    return new PushSubscribeDto(subscription.endpoint, json.keys?.p256dh ?? '', json.keys?.auth ?? '')
  }

  toJson(): Record<string, unknown> {
    return { endpoint: this.endpoint, keys: { p256dh: this.p256dh, auth: this.auth } }
  }
}

export class PushUnsubscribeDto {
  readonly endpoint: string

  constructor(endpoint: string) {
    this.endpoint = endpoint
  }

  toJson(): Record<string, unknown> {
    return { endpoint: this.endpoint }
  }
}
