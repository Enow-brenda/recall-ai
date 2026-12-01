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

  constructor(id: string, conversationId: string, direction: MessageDirection, content: string, status: MessageStatus, sources: SourceDto[], createdAt: Date) {
    this.id = id
    this.conversationId = conversationId
    this.direction = direction
    this.content = content
    this.status = status
    this.sources = sources
    this.createdAt = createdAt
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
    )
  }

  /** A question typed in this browser, shown before the server confirms it. */
  static pendingQuestion(conversationId: string, content: string): ChatMessageDto {
    return new ChatMessageDto(`local_${Date.now()}`, conversationId, 'user', content, 'pending', [], new Date())
  }

  withStatus(status: MessageStatus): ChatMessageDto {
    return new ChatMessageDto(this.id, this.conversationId, this.direction, this.content, status, this.sources, this.createdAt)
  }

  isFromUser(): boolean {
    return this.direction === 'user'
  }
}

export class ChatResponseDto {
  readonly conversation: ConversationDto
  readonly message: ChatMessageDto

  constructor(conversation: ConversationDto, message: ChatMessageDto) {
    this.conversation = conversation
    this.message = message
  }

  static fromJson(json: unknown, path = '$'): ChatResponseDto {
    const r = new JsonReader(json, path)
    return new ChatResponseDto(r.object('conversation', ConversationDto.fromJson), r.object('message', ChatMessageDto.fromJson))
  }
}

export class ChatRequestDto {
  readonly message: string
  readonly conversationId: string | null
  readonly accountIds: string[] | null

  constructor(message: string, conversationId: string | null = null, accountIds: string[] | null = null) {
    this.message = message
    this.conversationId = conversationId
    this.accountIds = accountIds
  }

  toJson(): Record<string, unknown> {
    return { message: this.message, conversation_id: this.conversationId, account_ids: this.accountIds }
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
