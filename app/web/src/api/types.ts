import type { AccountSummaryDto, ConnectRedirectDto, ProviderInfoDto } from './dto/account_dto'
import type { ChatMessageDto, ChatRequestDto, ChatResponseDto, ConversationDto, CreateConversationDto } from './dto/chat_dto'
import type { SupportRequestDto } from './dto/support_dto'
import type { DeleteAccountDto, UsageStatsDto, UserProfileDto } from './dto/user_dto'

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
    toggle: (accountId: string) => Promise<AccountSummaryDto>
    connect: (provider: string) => Promise<ConnectRedirectDto>
  }
  conversations: {
    list: () => Promise<ConversationDto[]>
    create: (request: CreateConversationDto) => Promise<ConversationDto>
    messages: (conversationId: string) => Promise<ChatMessageDto[]>
    delete: (conversationId: string) => Promise<void>
  }
  chat: {
    send: (request: ChatRequestDto) => Promise<ChatResponseDto>
  }
  support: {
    send: (request: SupportRequestDto) => Promise<void>
  }
}
