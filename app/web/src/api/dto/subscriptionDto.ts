import { ApiContractError, JsonReader } from '../json'

export const UNSUBSCRIBE_OPTIONS = ['one_click', 'link', 'mailto', 'none'] as const
export type UnsubscribeOption = (typeof UNSUBSCRIBE_OPTIONS)[number]

export const UNSUBSCRIBE_OUTCOMES = ['unsubscribed', 'open_link', 'open_mailto'] as const
export type UnsubscribeOutcome = (typeof UNSUBSCRIBE_OUTCOMES)[number]

export class SubscriptionDto {
  readonly accountId: string
  readonly accountLabel: string | null
  readonly senderAddress: string
  readonly senderName: string | null
  readonly emailCount: number
  readonly lastSubject: string | null
  readonly lastSentAt: Date
  readonly option: UnsubscribeOption
  readonly unsubscribedAt: Date | null

  constructor(
    accountId: string,
    accountLabel: string | null,
    senderAddress: string,
    senderName: string | null,
    emailCount: number,
    lastSubject: string | null,
    lastSentAt: Date,
    option: UnsubscribeOption,
    unsubscribedAt: Date | null,
  ) {
    this.accountId = accountId
    this.accountLabel = accountLabel
    this.senderAddress = senderAddress
    this.senderName = senderName
    this.emailCount = emailCount
    this.lastSubject = lastSubject
    this.lastSentAt = lastSentAt
    this.option = option
    this.unsubscribedAt = unsubscribedAt
  }

  /** Unique per inbox and sender. */
  get key(): string {
    return `${this.accountId}:${this.senderAddress}`
  }

  static fromJson(json: unknown, path = '$'): SubscriptionDto {
    const r = new JsonReader(json, path)
    return new SubscriptionDto(
      r.id('account_id'),
      r.optionalString('account_label'),
      r.string('sender_address'),
      r.optionalString('sender_name'),
      r.number('email_count'),
      r.optionalString('last_subject'),
      r.date('last_sent_at'),
      r.oneOf('option', UNSUBSCRIBE_OPTIONS),
      r.optionalDate('unsubscribed_at'),
    )
  }
}

export class UnsubscribeRequestDto {
  readonly accountId: string
  readonly senderAddress: string

  constructor(accountId: string, senderAddress: string) {
    this.accountId = accountId
    this.senderAddress = senderAddress
  }

  toJson(): Record<string, unknown> {
    return { account_id: this.accountId, sender_address: this.senderAddress }
  }
}

export class UnsubscribeResultDto {
  readonly outcome: UnsubscribeOutcome
  /** The sender's page (http/https) or a mailto: link; null when already done. */
  readonly url: string | null
  readonly subscription: SubscriptionDto

  constructor(outcome: UnsubscribeOutcome, url: string | null, subscription: SubscriptionDto) {
    this.outcome = outcome
    this.url = url
    this.subscription = subscription
  }

  static fromJson(json: unknown, path = '$'): UnsubscribeResultDto {
    const r = new JsonReader(json, path)
    const outcome = r.oneOf('outcome', UNSUBSCRIBE_OUTCOMES)
    let url: string | null = null
    if (outcome === 'open_link') {
      url = r.safeUrl('url')
      if (!url) throw new ApiContractError(`${path}.url`, 'an http(s) link')
    } else if (outcome === 'open_mailto') {
      url = r.string('url')
      if (!url.toLowerCase().startsWith('mailto:')) throw new ApiContractError(`${path}.url`, 'a mailto: link')
    }
    return new UnsubscribeResultDto(outcome, url, r.object('subscription', SubscriptionDto.fromJson))
  }
}
