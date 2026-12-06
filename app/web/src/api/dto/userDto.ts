import { JsonReader } from '../json'

export const UNLIMITED_QUERIES = -1
export const DELETE_CONFIRMATION = 'DELETE'

export class PlanInfoDto {
  readonly id: string
  readonly name: string
  readonly maxDailyQueries: number
  readonly memoryLimitGb: number

  constructor(id: string, name: string, maxDailyQueries: number, memoryLimitGb: number) {
    this.id = id
    this.name = name
    this.maxDailyQueries = maxDailyQueries
    this.memoryLimitGb = memoryLimitGb
  }

  static fromJson(json: unknown, path = '$'): PlanInfoDto {
    const r = new JsonReader(json, path)
    return new PlanInfoDto(r.id('id'), r.string('name'), r.number('max_daily_queries'), r.number('memory_limit_gb'))
  }

  isUnlimited(): boolean {
    return this.maxDailyQueries === UNLIMITED_QUERIES
  }
}

export class UserProfileDto {
  readonly id: string
  readonly name: string | null
  readonly primaryEmail: string
  readonly profilePictureUrl: string | null
  readonly plan: PlanInfoDto
  readonly planUsage: number
  readonly lastPlanReset: Date
  readonly createdAt: Date
  /** Can open the admin panel (the email is in the server's ADMIN_EMAILS). */
  readonly isAdmin: boolean

  constructor(id: string, name: string | null, primaryEmail: string, profilePictureUrl: string | null, plan: PlanInfoDto, planUsage: number, lastPlanReset: Date, createdAt: Date, isAdmin: boolean) {
    this.id = id
    this.name = name
    this.primaryEmail = primaryEmail
    this.profilePictureUrl = profilePictureUrl
    this.plan = plan
    this.planUsage = planUsage
    this.lastPlanReset = lastPlanReset
    this.createdAt = createdAt
    this.isAdmin = isAdmin
  }

  static fromJson(json: unknown, path = '$'): UserProfileDto {
    const r = new JsonReader(json, path)
    return new UserProfileDto(
      r.id('id'),
      r.optionalString('name'),
      r.string('primary_email'),
      r.safeUrl('profile_picture_url'),
      r.object('plan', PlanInfoDto.fromJson),
      r.number('plan_usage'),
      r.date('last_plan_reset'),
      r.date('created_at'),
      r.optionalBoolean('is_admin'),
    )
  }

  displayName(): string {
    return this.name ?? this.primaryEmail
  }
}

export class UsageStatsDto {
  readonly emailsIndexed: number
  readonly attachments: number
  readonly links: number
  readonly conversations: number
  readonly messagesSent: number
  readonly quotaUsed: number
  readonly quotaLimit: number
  readonly storageUsed: number

  constructor(emailsIndexed: number, attachments: number, links: number, conversations: number, messagesSent: number, quotaUsed: number, quotaLimit: number, storageUsed: number) {
    this.emailsIndexed = emailsIndexed
    this.attachments = attachments
    this.links = links
    this.conversations = conversations
    this.messagesSent = messagesSent
    this.quotaUsed = quotaUsed
    this.quotaLimit = quotaLimit
    this.storageUsed = storageUsed
  }

  static fromJson(json: unknown, path = '$'): UsageStatsDto {
    const r = new JsonReader(json, path)
    return new UsageStatsDto(
      r.number('emails_indexed'),
      r.number('attachments'),
      r.number('links'),
      r.number('conversations'),
      r.number('messages_sent'),
      r.number('quota_used'),
      r.number('quota_limit'),
      r.number('storage_used'),
    )
  }
}

export class DeleteAccountDto {
  readonly confirm: string

  constructor(confirm: string) {
    this.confirm = confirm
  }

  toJson(): Record<string, unknown> {
    return { confirm: this.confirm }
  }
}
