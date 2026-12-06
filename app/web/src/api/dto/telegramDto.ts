import { ApiContractError, JsonReader } from '../json'

export const ALERT_CATEGORIES = ['important', 'personal', 'updates', 'social', 'promotions', 'forums', 'newsletters'] as const
export type AlertCategory = (typeof ALERT_CATEGORIES)[number]

/** Ready-made topics; anything else in importantTopics is the user's own words. */
export const PRESET_TOPICS = ['tech', 'events', 'football', 'school'] as const
export type PresetTopic = (typeof PRESET_TOPICS)[number]
export const MAX_IMPORTANT_SENDERS = 50
export const MAX_IMPORTANT_TOPICS = 20

export class TelegramStatusDto {
  readonly available: boolean
  readonly linked: boolean
  readonly username: string | null
  readonly alertsEnabled: boolean
  readonly alertCategories: AlertCategory[]
  readonly importantSenders: string[]
  readonly importantTopics: string[]
  readonly digestEnabled: boolean
  readonly digestHour: number
  readonly timeZone: string
  readonly botUsername: string | null

  constructor(
    available: boolean,
    linked: boolean,
    username: string | null,
    alertsEnabled: boolean,
    alertCategories: AlertCategory[],
    importantSenders: string[],
    importantTopics: string[],
    digestEnabled: boolean,
    digestHour: number,
    timeZone: string,
    botUsername: string | null,
  ) {
    this.available = available
    this.linked = linked
    this.username = username
    this.alertsEnabled = alertsEnabled
    this.alertCategories = alertCategories
    this.importantSenders = importantSenders
    this.importantTopics = importantTopics
    this.digestEnabled = digestEnabled
    this.digestHour = digestHour
    this.timeZone = timeZone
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
      r.optionalList('important_senders', readString),
      r.optionalList('important_topics', readString),
      r.boolean('digest_enabled'),
      r.number('digest_hour'),
      r.string('time_zone'),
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

function readString(json: unknown, path: string): string {
  if (typeof json !== 'string') throw new ApiContractError(path, 'a string')
  return json
}

function readAlertCategory(json: unknown, path: string): AlertCategory {
  if (typeof json !== 'string' || !(ALERT_CATEGORIES as readonly string[]).includes(json)) {
    throw new ApiContractError(path, `one of ${ALERT_CATEGORIES.join(', ')}`)
  }
  return json as AlertCategory
}

export interface TelegramSettingsChange {
  alertsEnabled?: boolean
  alertCategories?: AlertCategory[]
  importantSenders?: string[]
  importantTopics?: string[]
  digestEnabled?: boolean
  digestHour?: number
  timeZone?: string
}

/** A change to the Telegram settings; fields left out keep their value. */
export class TelegramSettingsDto {
  readonly change: TelegramSettingsChange

  constructor(change: TelegramSettingsChange) {
    this.change = change
  }

  toJson(): Record<string, unknown> {
    const json: Record<string, unknown> = {}
    if (this.change.alertsEnabled !== undefined) json.alerts_enabled = this.change.alertsEnabled
    if (this.change.alertCategories !== undefined) json.alert_categories = this.change.alertCategories
    if (this.change.importantSenders !== undefined) json.important_senders = this.change.importantSenders
    if (this.change.importantTopics !== undefined) json.important_topics = this.change.importantTopics
    if (this.change.digestEnabled !== undefined) json.digest_enabled = this.change.digestEnabled
    if (this.change.digestHour !== undefined) json.digest_hour = this.change.digestHour
    if (this.change.timeZone !== undefined) json.time_zone = this.change.timeZone
    return json
  }
}

export class SenderSuggestionDto {
  readonly address: string
  readonly name: string | null
  readonly emailCount: number

  constructor(address: string, name: string | null, emailCount: number) {
    this.address = address
    this.name = name
    this.emailCount = emailCount
  }

  static fromJson(json: unknown, path = '$'): SenderSuggestionDto {
    const r = new JsonReader(json, path)
    return new SenderSuggestionDto(r.string('address'), r.optionalString('name'), r.number('email_count'))
  }
}
