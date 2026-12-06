import type { AccountSummaryDto, ConnectRedirectDto, ExtendSyncDto, ProviderInfoDto } from './dto/accountDto'
import type { AdminStatsDto } from './dto/adminDto'
import type {
  AttachmentDto,
  ChatMessageDto,
  ChatRequestDto,
  ChatResponseDto,
  ConversationDto,
  CreateConversationDto,
  DeletedMessagesDto,
  EditMessageDto,
  TranscriptionDto,
} from './dto/chatDto'
import type { EmailDetailDto } from './dto/emailDto'
import type { PushStatusDto, PushSubscribeDto, PushUnsubscribeDto } from './dto/pushDto'
import type { SubscriptionDto, UnsubscribeRequestDto, UnsubscribeResultDto } from './dto/subscriptionDto'
import type { SupportRequestDto } from './dto/supportDto'
import type { SenderSuggestionDto, TelegramConnectDto, TelegramSettingsDto, TelegramStatusDto } from './dto/telegramDto'
import type { AcceptTesterDto, JoinTestTeamDto, TesterRequestDto } from './dto/testerDto'
import type { DeleteAccountDto, UsageStatsDto, UserProfileDto } from './dto/userDto'

/**
 * Everything the web app can ask the API. Inputs and outputs are DTO objects;
 * raw JSON never leaves the API layer. Implemented by the real HTTP client
 * and by the sample-data mode.
 */
export interface Api {
  auth: {
    logout: () => Promise<void>
  }
  users: {
    profile: () => Promise<UserProfileDto>
    stats: () => Promise<UsageStatsDto>
    delete: (request: DeleteAccountDto) => Promise<void>
  }
  accounts: {
    providers: () => Promise<ProviderInfoDto[]>
    list: () => Promise<AccountSummaryDto[]>
    sync: (accountId: string) => Promise<void>
    /** Sync further back in time; returns every account with its new sync state. */
    extendSync: (request: ExtendSyncDto) => Promise<AccountSummaryDto[]>
    toggle: (accountId: string) => Promise<AccountSummaryDto>
    connect: (provider: string) => Promise<ConnectRedirectDto>
  }
  conversations: {
    list: () => Promise<ConversationDto[]>
    create: (request: CreateConversationDto) => Promise<ConversationDto>
    messages: (conversationId: string) => Promise<ChatMessageDto[]>
    delete: (conversationId: string) => Promise<void>
    editMessage: (conversationId: string, messageId: string, request: EditMessageDto) => Promise<ChatResponseDto>
    deleteMessage: (conversationId: string, messageId: string) => Promise<DeletedMessagesDto>
  }
  chat: {
    send: (request: ChatRequestDto) => Promise<ChatResponseDto>
    upload: (file: File) => Promise<AttachmentDto>
    transcribe: (audio: Blob) => Promise<TranscriptionDto>
  }
  support: {
    send: (request: SupportRequestDto) => Promise<void>
  }
  telegram: {
    status: () => Promise<TelegramStatusDto>
    connect: () => Promise<TelegramConnectDto>
    update: (request: TelegramSettingsDto) => Promise<TelegramStatusDto>
    disconnect: () => Promise<TelegramStatusDto>
    senders: () => Promise<SenderSuggestionDto[]>
  }
  emails: {
    /** The whole email behind a chat source (`SourceDto.refId`: an email or one of its attachments). */
    get: (sourceId: string) => Promise<EmailDetailDto>
  }
  subscriptions: {
    list: () => Promise<SubscriptionDto[]>
    unsubscribe: (request: UnsubscribeRequestDto) => Promise<UnsubscribeResultDto>
  }
  push: {
    status: () => Promise<PushStatusDto>
    subscribe: (request: PushSubscribeDto) => Promise<PushStatusDto>
    unsubscribe: (request: PushUnsubscribeDto) => Promise<PushStatusDto>
  }
  testers: {
    /** Public: ask to join the test team. */
    join: (request: JoinTestTeamDto) => Promise<void>
  }
  /** Admins only (ADMIN_EMAILS on the server). */
  admin: {
    stats: () => Promise<AdminStatsDto>
    testers: () => Promise<TesterRequestDto[]>
    accept: (requestId: string, request: AcceptTesterDto) => Promise<TesterRequestDto>
    decline: (requestId: string) => Promise<TesterRequestDto>
  }
}
