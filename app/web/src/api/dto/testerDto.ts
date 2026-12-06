import { JsonReader } from '../json'

export const TESTER_STATUSES = ['pending', 'accepted', 'declined'] as const
export type TesterStatus = (typeof TESTER_STATUSES)[number]
export const MAX_MOTIVATION_CHARS = 1000

/** Asking to join the test team, from the landing page. */
export class JoinTestTeamDto {
  readonly name: string
  readonly email: string
  readonly motivation: string

  constructor(name: string, email: string, motivation: string = '') {
    this.name = name
    this.email = email
    this.motivation = motivation
  }

  toJson(): Record<string, unknown> {
    return { name: this.name, email: this.email, motivation: this.motivation || null }
  }
}

/** A join request, as the admin panel shows it. */
export class TesterRequestDto {
  readonly id: string
  readonly name: string
  readonly email: string
  readonly motivation: string | null
  readonly status: TesterStatus
  readonly createdAt: Date
  readonly decidedAt: Date | null
  readonly notifiedAt: Date | null

  constructor(
    id: string,
    name: string,
    email: string,
    motivation: string | null,
    status: TesterStatus,
    createdAt: Date,
    decidedAt: Date | null,
    notifiedAt: Date | null,
  ) {
    this.id = id
    this.name = name
    this.email = email
    this.motivation = motivation
    this.status = status
    this.createdAt = createdAt
    this.decidedAt = decidedAt
    this.notifiedAt = notifiedAt
  }

  static fromJson(json: unknown, path = '$'): TesterRequestDto {
    const r = new JsonReader(json, path)
    return new TesterRequestDto(
      r.id('id'),
      r.string('name'),
      r.string('email'),
      r.optionalString('motivation'),
      r.oneOf('status', TESTER_STATUSES),
      r.date('created_at'),
      r.optionalDate('decided_at'),
      r.optionalDate('notified_at'),
    )
  }
}

/** Accept a request; the note is added to the acceptance email. */
export class AcceptTesterDto {
  readonly note: string

  constructor(note: string = '') {
    this.note = note
  }

  toJson(): Record<string, unknown> {
    return { note: this.note.trim() || null }
  }
}
