import { JsonReader } from '../json'

export class TelegramStatusDto {
  readonly available: boolean
  readonly linked: boolean
  readonly username: string | null
  readonly alertsEnabled: boolean
  readonly botUsername: string | null

  constructor(available: boolean, linked: boolean, username: string | null, alertsEnabled: boolean, botUsername: string | null) {
    this.available = available
    this.linked = linked
    this.username = username
    this.alertsEnabled = alertsEnabled
    this.botUsername = botUsername
  }

  static fromJson(json: unknown, path = '$'): TelegramStatusDto {
    const r = new JsonReader(json, path)
    return new TelegramStatusDto(
      r.boolean('available'),
      r.boolean('linked'),
      r.optionalString('username'),
      r.boolean('alerts_enabled'),
      r.optionalString('bot_username'),
    )
  }
}

export class TelegramConnectDto {
  readonly url: string
  readonly expiresInSeconds: number

  constructor(url: string, expiresInSeconds: number) {
    this.url = url
    this.expiresInSeconds = expiresInSeconds
  }

  static fromJson(json: unknown, path = '$'): TelegramConnectDto {
    const r = new JsonReader(json, path)
    const url = r.string('url')
    // Only ever open Telegram's own deep links.
    if (!url.startsWith('https://t.me/')) throw new Error('Refusing to open an unexpected Telegram link')
    return new TelegramConnectDto(url, r.number('expires_in_seconds'))
  }
}

export class TelegramSettingsDto {
  readonly alertsEnabled: boolean

  constructor(alertsEnabled: boolean) {
    this.alertsEnabled = alertsEnabled
  }

  toJson(): Record<string, unknown> {
    return { alerts_enabled: this.alertsEnabled }
  }
}
