import { ApiContractError, JsonReader } from '../json'

export const ALERT_CATEGORIES = ['important', 'personal', 'updates', 'social', 'promotions', 'forums', 'newsletters'] as const
export type AlertCategory = (typeof ALERT_CATEGORIES)[number]

export class TelegramStatusDto {
  readonly available: boolean
  readonly linked: boolean
  readonly username: string | null
  readonly alertsEnabled: boolean
  readonly alertCategories: AlertCategory[]
  readonly botUsername: string | null

  constructor(
    available: boolean,
    linked: boolean,
    username: string | null,
    alertsEnabled: boolean,
    alertCategories: AlertCategory[],
    botUsername: string | null,
  ) {
    this.available = available
    this.linked = linked
    this.username = username
    this.alertsEnabled = alertsEnabled
    this.alertCategories = alertCategories
    this.botUsername = botUsername
  }

  static fromJson(json: unknown, path = '$'): TelegramStatusDto {
    const r = new JsonReader(json, path)
    return new TelegramStatusDto(
      r.boolean('available'),
      r.boolean('linked'),
      r.optionalString('username'),
      r.boolean('alerts_enabled'),
      r.optionalList('alert_categories', readAlertCategory),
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

function readAlertCategory(json: unknown, path: string): AlertCategory {
  if (typeof json !== 'string' || !(ALERT_CATEGORIES as readonly string[]).includes(json)) {
    throw new ApiContractError(path, `one of ${ALERT_CATEGORIES.join(', ')}`)
  }
  return json as AlertCategory
}

/** A change to the Telegram settings; fields left null keep their value. */
export class TelegramSettingsDto {
  readonly alertsEnabled: boolean | null
  readonly alertCategories: AlertCategory[] | null

  constructor(alertsEnabled: boolean | null, alertCategories: AlertCategory[] | null = null) {
    this.alertsEnabled = alertsEnabled
    this.alertCategories = alertCategories
  }

  toJson(): Record<string, unknown> {
    const json: Record<string, unknown> = {}
    if (this.alertsEnabled !== null) json.alerts_enabled = this.alertsEnabled
    if (this.alertCategories !== null) json.alert_categories = this.alertCategories
    return json
  }
}
