import { JsonReader } from '../json'

export const BODY_FORMATS = ['text', 'html'] as const
export type BodyFormat = (typeof BODY_FORMATS)[number]

export class EmailAttachmentDto {
  readonly id: string
  readonly filename: string
  readonly mimeType: string | null
  readonly sizeBytes: number | null

  constructor(id: string, filename: string, mimeType: string | null, sizeBytes: number | null) {
    this.id = id
    this.filename = filename
    this.mimeType = mimeType
    this.sizeBytes = sizeBytes
  }

  static fromJson(json: unknown, path = '$'): EmailAttachmentDto {
    const r = new JsonReader(json, path)
    return new EmailAttachmentDto(r.id('id'), r.string('filename'), r.optionalString('mime_type'), r.optionalNumber('size_bytes'))
  }
}

export class EmailLinkDto {
  readonly url: string
  readonly domain: string | null

  constructor(url: string, domain: string | null) {
    this.url = url
    this.domain = domain
  }

  /** Links that are not http(s) are dropped by the caller (url is null). */
  static fromJson(json: unknown, path = '$'): EmailLinkDto | null {
    const r = new JsonReader(json, path)
    const url = r.safeUrl('url')
    return url ? new EmailLinkDto(url, r.optionalString('domain')) : null
  }
}

/** A whole stored email, read in the chat's side panel. */
export class EmailDetailDto {
  readonly id: string
  readonly accountLabel: string | null
  readonly subject: string | null
  readonly sender: string | null
  readonly sentAt: Date
  readonly body: string
  readonly bodyFormat: BodyFormat
  readonly url: string | null
  readonly attachments: EmailAttachmentDto[]
  readonly links: EmailLinkDto[]
  readonly focusAttachmentId: string | null

  constructor(
    id: string,
    accountLabel: string | null,
    subject: string | null,
    sender: string | null,
    sentAt: Date,
    body: string,
    bodyFormat: BodyFormat,
    url: string | null,
    attachments: EmailAttachmentDto[],
    links: EmailLinkDto[],
    focusAttachmentId: string | null,
  ) {
    this.id = id
    this.accountLabel = accountLabel
    this.subject = subject
    this.sender = sender
    this.sentAt = sentAt
    this.body = body
    this.bodyFormat = bodyFormat
    this.url = url
    this.attachments = attachments
    this.links = links
    this.focusAttachmentId = focusAttachmentId
  }

  static fromJson(json: unknown, path = '$'): EmailDetailDto {
    const r = new JsonReader(json, path)
    return new EmailDetailDto(
      r.id('id'),
      r.optionalString('account_label'),
      r.optionalString('subject'),
      r.optionalString('sender'),
      r.date('sent_at'),
      r.string('body'),
      r.oneOf('body_format', BODY_FORMATS),
      r.safeUrl('url'),
      r.optionalList('attachments', EmailAttachmentDto.fromJson),
      r.optionalList('links', EmailLinkDto.fromJson).filter((link): link is EmailLinkDto => link !== null),
      r.optionalString('focus_attachment_id'),
    )
  }
}
