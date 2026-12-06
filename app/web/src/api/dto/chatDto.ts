import { JsonReader } from '../json'

export const SOURCE_TYPES = ['email', 'attachment', 'link'] as const
export type SourceType = (typeof SOURCE_TYPES)[number]

export const MESSAGE_DIRECTIONS = ['user', 'assistant'] as const
export type MessageDirection = (typeof MESSAGE_DIRECTIONS)[number]

export const MESSAGE_STATUSES = ['pending', 'sent', 'error'] as const
export type MessageStatus = (typeof MESSAGE_STATUSES)[number]

export class SourceDto {
  readonly type: SourceType
  readonly refId: string
  readonly accountLabel: string | null
  readonly subject: string | null
  readonly sender: string | null
  readonly snippet: string
  readonly url: string | null

  constructor(type: SourceType, refId: string, accountLabel: string | null, subject: string | null, sender: string | null, snippet: string, url: string | null) {
    this.type = type
    this.refId = refId
    this.accountLabel = accountLabel
    this.subject = subject
    this.sender = sender
    this.snippet = snippet
    this.url = url
  }

  static fromJson(json: unknown, path = '$'): SourceDto {
    const r = new JsonReader(json, path)
    return new SourceDto(
      r.oneOf('type', SOURCE_TYPES),
      r.id('ref_id'),
      r.optionalString('account_label'),
      r.optionalString('subject'),
      r.optionalString('sender'),
      r.string('snippet'),
      r.safeUrl('url'),
    )
  }
}

/** An image or file attached to a question. `url` is relative to the app (cookie auth). */
export class AttachmentDto {
  readonly id: string
  readonly filename: string
  readonly mimeType: string
  readonly sizeBytes: number
  readonly isImage: boolean
  readonly url: string

  constructor(id: string, filename: string, mimeType: string, sizeBytes: number, isImage: boolean, url: string) {
    this.id = id
    this.filename = filename
    this.mimeType = mimeType
    this.sizeBytes = sizeBytes
    this.isImage = isImage
    this.url = url
  }

  static fromJson(json: unknown, path = '$'): AttachmentDto {
    const r = new JsonReader(json, path)
    return new AttachmentDto(
      r.id('id'),
      r.string('filename'),
      r.string('mime_type'),
      r.number('size_bytes'),
      r.boolean('is_image'),
      r.localPath('url'),
    )
  }
}

export class ConversationDto {
  readonly id: string
  readonly title: string
  readonly startedAt: Date
  readonly lastModifiedAt: Date

  constructor(id: string, title: string, startedAt: Date, lastModifiedAt: Date) {
    this.id = id
    this.title = title
    this.startedAt = startedAt
    this.lastModifiedAt = lastModifiedAt
  }

  static fromJson(json: unknown, path = '$'): ConversationDto {
    const r = new JsonReader(json, path)
    return new ConversationDto(r.id('id'), r.string('title'), r.date('started_at'), r.date('last_modified_at'))
  }
}

export class ChatMessageDto {
  readonly id: string
  readonly conversationId: string
  readonly direction: MessageDirection
  readonly content: string
  readonly status: MessageStatus
  readonly sources: SourceDto[]
  readonly createdAt: Date
  readonly attachments: AttachmentDto[]
  readonly editedAt: Date | null
  /** An answer that found nothing: how many months back Recall offers to search next. */
  readonly syncOfferMonths: number | null

  constructor(
    id: string,
    conversationId: string,
    direction: MessageDirection,
    content: string,
    status: MessageStatus,
    sources: SourceDto[],
    createdAt: Date,
    attachments: AttachmentDto[] = [],
    editedAt: Date | null = null,
    syncOfferMonths: number | null = null,
  ) {
    this.id = id
    this.conversationId = conversationId
    this.direction = direction
    this.content = content
    this.status = status
    this.sources = sources
    this.createdAt = createdAt
    this.attachments = attachments
    this.editedAt = editedAt
    this.syncOfferMonths = syncOfferMonths
  }

  static fromJson(json: unknown, path = '$'): ChatMessageDto {
    const r = new JsonReader(json, path)
    return new ChatMessageDto(
      r.id('id'),
      r.id('conversation_id'),
      r.oneOf('direction', MESSAGE_DIRECTIONS),
      r.string('content'),
      r.oneOf('status', MESSAGE_STATUSES),
      r.optionalList('sources', SourceDto.fromJson),
      r.date('created_at'),
      r.optionalList('attachments', AttachmentDto.fromJson),
      r.optionalDate('edited_at'),
      r.optionalNumber('sync_offer_months'),
    )
  }

  /** A question typed in this browser, shown before the server confirms it. */
  static pendingQuestion(conversationId: string, content: string, attachments: AttachmentDto[] = []): ChatMessageDto {
    return new ChatMessageDto(`local_${Date.now()}`, conversationId, 'user', content, 'pending', [], new Date(), attachments)
  }

  isLocal(): boolean {
    return this.id.startsWith('local_')
  }

  withStatus(status: MessageStatus): ChatMessageDto {
    return new ChatMessageDto(this.id, this.conversationId, this.direction, this.content, status, this.sources, this.createdAt, this.attachments, this.editedAt, this.syncOfferMonths)
  }

  /** The same question with new text, shown while the server answers it again. */
  withEdit(content: string): ChatMessageDto {
    return new ChatMessageDto(this.id, this.conversationId, this.direction, content, 'pending', this.sources, this.createdAt, this.attachments, new Date())
  }

  isFromUser(): boolean {
    return this.direction === 'user'
  }
}

export class ChatResponseDto {
  readonly conversation: ConversationDto
  /** The question as the server stored it (real id, time, attachments). */
  readonly question: ChatMessageDto
  readonly message: ChatMessageDto

  constructor(conversation: ConversationDto, question: ChatMessageDto, message: ChatMessageDto) {
    this.conversation = conversation
    this.question = question
    this.message = message
  }

  static fromJson(json: unknown, path = '$'): ChatResponseDto {
    const r = new JsonReader(json, path)
    return new ChatResponseDto(
      r.object('conversation', ConversationDto.fromJson),
      r.object('question', ChatMessageDto.fromJson),
      r.object('message', ChatMessageDto.fromJson),
    )
  }
}

export class DeletedMessagesDto {
  readonly deletedIds: string[]

  constructor(deletedIds: string[]) {
    this.deletedIds = deletedIds
  }

  static fromJson(json: unknown, path = '$'): DeletedMessagesDto {
    const r = new JsonReader(json, path)
    return new DeletedMessagesDto(r.list('deleted_ids', (item, itemPath) => new JsonReader({ id: item }, itemPath).id('id')))
  }
}

export class TranscriptionDto {
  readonly text: string

  constructor(text: string) {
    this.text = text
  }

  static fromJson(json: unknown, path = '$'): TranscriptionDto {
    return new TranscriptionDto(new JsonReader(json, path).string('text'))
  }
}

export class EditMessageDto {
  readonly content: string

  constructor(content: string) {
    this.content = content
  }

  toJson(): Record<string, unknown> {
    return { content: this.content }
  }
}

export class ChatRequestDto {
  readonly message: string
  readonly conversationId: string | null
  readonly accountIds: string[] | null
  readonly attachmentIds: string[]

  constructor(message: string, conversationId: string | null = null, accountIds: string[] | null = null, attachmentIds: string[] = []) {
    this.message = message
    this.conversationId = conversationId
    this.accountIds = accountIds
    this.attachmentIds = attachmentIds
  }

  toJson(): Record<string, unknown> {
    return {
      message: this.message,
      conversation_id: this.conversationId,
      account_ids: this.accountIds,
      attachment_ids: this.attachmentIds.length ? this.attachmentIds : null,
    }
  }
}

export class CreateConversationDto {
  readonly title: string | null

  constructor(title: string | null = null) {
    this.title = title
  }

  toJson(): Record<string, unknown> {
    return { title: this.title }
  }
}
