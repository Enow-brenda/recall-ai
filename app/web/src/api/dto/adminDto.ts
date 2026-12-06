import { JsonReader } from '../json'

/** One UTC day of activity: counts only, never content. */
export class DailyActivityDto {
  readonly day: string // YYYY-MM-DD
  readonly messages: number
  readonly tokens: number

  constructor(day: string, messages: number, tokens: number) {
    this.day = day
    this.messages = messages
    this.tokens = tokens
  }

  static fromJson(json: unknown, path = '$'): DailyActivityDto {
    const r = new JsonReader(json, path)
    return new DailyActivityDto(r.string('day'), r.number('messages'), r.number('tokens'))
  }
}

export class AdminStatsDto {
  readonly totalUsers: number
  readonly newUsersToday: number
  readonly activeUsersToday: number
  readonly messagesToday: number
  readonly tokensToday: number
  readonly tokensTotal: number
  readonly pendingTesterRequests: number
  readonly days: DailyActivityDto[]

  constructor(
    totalUsers: number,
    newUsersToday: number,
    activeUsersToday: number,
    messagesToday: number,
    tokensToday: number,
    tokensTotal: number,
    pendingTesterRequests: number,
    days: DailyActivityDto[],
  ) {
    this.totalUsers = totalUsers
    this.newUsersToday = newUsersToday
    this.activeUsersToday = activeUsersToday
    this.messagesToday = messagesToday
    this.tokensToday = tokensToday
    this.tokensTotal = tokensTotal
    this.pendingTesterRequests = pendingTesterRequests
    this.days = days
  }

  static fromJson(json: unknown, path = '$'): AdminStatsDto {
    const r = new JsonReader(json, path)
    return new AdminStatsDto(
      r.number('total_users'),
      r.number('new_users_today'),
      r.number('active_users_today'),
      r.number('messages_today'),
      r.number('tokens_today'),
      r.number('tokens_total'),
      r.number('pending_tester_requests'),
      r.list('days', DailyActivityDto.fromJson),
    )
  }
}
