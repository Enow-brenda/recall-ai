import { JsonReader } from '../json'

export const AUTH_TYPES = ['oauth', 'phone_verification'] as const
export type AuthType = (typeof AUTH_TYPES)[number]

export class ProviderInfoDto {
  readonly key: string
  readonly displayName: string
  readonly authType: AuthType
  readonly isActive: boolean

  constructor(key: string, displayName: string, authType: AuthType, isActive: boolean) {
    this.key = key
    this.displayName = displayName
    this.authType = authType
    this.isActive = isActive
  }

  static fromJson(json: unknown, path = '$'): ProviderInfoDto {
    const r = new JsonReader(json, path)
    return new ProviderInfoDto(r.string('key'), r.string('display_name'), r.oneOf('auth_type', AUTH_TYPES), r.boolean('is_active'))
  }
}

export class AccountSummaryDto {
  readonly id: string
  readonly providerKey: string
  readonly providerDisplayName: string
  readonly accountIdentifier: string
  readonly displayLabel: string
  readonly isActive: boolean
  readonly connectedAt: Date
  /** How many months back the user asked to sync. */
  readonly syncMonths: number
  /** How far back mail is stored; null before the first sync. */
  readonly syncedSince: Date | null
  readonly isSyncing: boolean
  /** Why the last sync failed, in words for the user. */
  readonly syncError: string | null

  constructor(
    id: string,
    providerKey: string,
    providerDisplayName: string,
    accountIdentifier: string,
    displayLabel: string,
    isActive: boolean,
    connectedAt: Date,
    syncMonths: number,
    syncedSince: Date | null,
    isSyncing: boolean,
    syncError: string | null,
  ) {
    this.id = id
    this.providerKey = providerKey
    this.providerDisplayName = providerDisplayName
    this.accountIdentifier = accountIdentifier
    this.displayLabel = displayLabel
    this.isActive = isActive
    this.connectedAt = connectedAt
    this.syncMonths = syncMonths
    this.syncedSince = syncedSince
    this.isSyncing = isSyncing
    this.syncError = syncError
  }

  static fromJson(json: unknown, path = '$'): AccountSummaryDto {
    const r = new JsonReader(json, path)
    return new AccountSummaryDto(
      r.id('id'),
      r.string('provider_key'),
      r.string('provider_display_name'),
      r.string('account_identifier'),
      r.string('display_label'),
      r.boolean('is_active'),
      r.date('connected_at'),
      r.number('sync_months'),
      r.optionalDate('synced_since'),
      r.boolean('is_syncing'),
      r.optionalString('sync_error'),
    )
  }
}

/** Sync further back: up to `months` months (the server stops at two years). */
export class ExtendSyncDto {
  readonly months: number
  readonly accountIds: string[] | null

  constructor(months: number, accountIds: string[] | null = null) {
    this.months = months
    this.accountIds = accountIds
  }

  toJson(): Record<string, unknown> {
    return { months: this.months, account_ids: this.accountIds }
  }
}

export class ConnectProviderDto {
  readonly provider: string

  constructor(provider: string) {
    this.provider = provider
  }

  toJson(): Record<string, unknown> {
    return { provider: this.provider }
  }
}

export class ConnectRedirectDto {
  readonly redirectUrl: string

  constructor(redirectUrl: string) {
    this.redirectUrl = redirectUrl
  }

  static fromJson(json: unknown, path = '$'): ConnectRedirectDto {
    const r = new JsonReader(json, path)
    const url = r.string('redirect_url')
    // Only follow redirects to Google's sign-in or back into this app.
    const allowed = url.startsWith('https://accounts.google.com/') || (url.startsWith('/') && !url.startsWith('//'))
    if (!allowed) throw new Error('Refusing to follow an unexpected sign-in redirect')
    return new ConnectRedirectDto(url)
  }
}
