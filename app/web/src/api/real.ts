import type { Api } from './types'
import { API_BASE } from './config'
import { ApiContractError, readList } from './json'
import { ApiResponseDto, parseNothing } from './dto/apiResponseDto'
import { AccountSummaryDto, ConnectProviderDto, ConnectRedirectDto, ProviderInfoDto } from './dto/accountDto'
import { AdminStatsDto } from './dto/adminDto'
import {
  AttachmentDto,
  ChatMessageDto,
  ChatResponseDto,
  ConversationDto,
  DeletedMessagesDto,
  TranscriptionDto,
} from './dto/chatDto'
import { EmailDetailDto } from './dto/emailDto'
import { PushStatusDto } from './dto/pushDto'
import { SubscriptionDto, UnsubscribeResultDto } from './dto/subscriptionDto'
import { SenderSuggestionDto, TelegramConnectDto, TelegramStatusDto } from './dto/telegramDto'
import { TesterRequestDto } from './dto/testerDto'
import { UsageStatsDto, UserProfileDto } from './dto/userDto'

const NETWORK_ERROR_STATUS = 0

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

type Parser<T> = (json: unknown, path: string) => T
type JsonBody = { toJson: () => Record<string, unknown> }
type Body = JsonBody | FormData

const listOf =
  <T>(parse: Parser<T>): Parser<T[]> =>
  (json, path) =>
    readList(json, parse, path)

/** Sends a request and turns the response into DTO objects, or throws ApiError. */
async function request<T>(method: string, path: string, parse: Parser<T>, body?: Body): Promise<T> {
  const isForm = body instanceof FormData
  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      credentials: 'same-origin',
      // The browser sets the multipart boundary itself for FormData.
      headers: body && !isForm ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? (isForm ? body : JSON.stringify(body.toJson())) : undefined,
    })
  } catch {
    throw new ApiError(NETWORK_ERROR_STATUS, 'Network error — check your connection.')
  }

  let envelope: ApiResponseDto<T>
  try {
    envelope = ApiResponseDto.fromJson(await response.json(), parse)
  } catch (error) {
    if (error instanceof ApiContractError) throw new ApiError(response.status, error.message)
    throw new ApiError(response.status, `Request failed with status ${response.status}`)
  }

  if (!response.ok || !envelope.success) {
    throw new ApiError(response.status, envelope.message || envelope.errors || `Request failed with status ${response.status}`)
  }
  return envelope.data as T
}

async function requestNothing(method: string, path: string, body?: JsonBody): Promise<void> {
  await request(method, path, parseNothing, body)
}

function messagePath(conversationId: string, messageId: string): string {
  return `/conversations/${encodeURIComponent(conversationId)}/messages/${encodeURIComponent(messageId)}`
}

function formWith(field: string, blob: Blob, filename: string): FormData {
  const form = new FormData()
  form.append(field, blob, filename)
  return form
}

function audioExtension(mimeType: string): string {
  if (mimeType.includes('ogg')) return 'ogg'
  if (mimeType.includes('mp4') || mimeType.includes('aac')) return 'm4a'
  return 'webm'
}

export const realApi: Api = {
  auth: {
    logout: () => requestNothing('POST', '/auth/logout'),
  },
  users: {
    profile: () => request('GET', '/users/me', UserProfileDto.fromJson),
    stats: () => request('GET', '/users/me/stats', UsageStatsDto.fromJson),
    delete: (deleteRequest) => requestNothing('DELETE', '/users/me', deleteRequest),
  },
  accounts: {
    providers: () => request('GET', '/accounts/providers', listOf(ProviderInfoDto.fromJson)),
    list: () => request('GET', '/accounts', listOf(AccountSummaryDto.fromJson)),
    sync: (accountId) => requestNothing('POST', `/accounts/${encodeURIComponent(accountId)}/sync`),
    extendSync: (extend) => request('POST', '/accounts/extend-sync', listOf(AccountSummaryDto.fromJson), extend),
    toggle: (accountId) => request('PATCH', `/accounts/${encodeURIComponent(accountId)}/toggle`, AccountSummaryDto.fromJson),
    connect: (provider) => request('POST', '/accounts/connect', ConnectRedirectDto.fromJson, new ConnectProviderDto(provider)),
  },
  conversations: {
    list: () => request('GET', '/conversations', listOf(ConversationDto.fromJson)),
    create: (createRequest) => request('POST', '/conversations', ConversationDto.fromJson, createRequest),
    messages: (conversationId) =>
      request('GET', `/conversations/${encodeURIComponent(conversationId)}`, listOf(ChatMessageDto.fromJson)),
    delete: (conversationId) => requestNothing('DELETE', `/conversations/${encodeURIComponent(conversationId)}`),
    editMessage: (conversationId, messageId, editRequest) =>
      request('PATCH', messagePath(conversationId, messageId), ChatResponseDto.fromJson, editRequest),
    deleteMessage: (conversationId, messageId) =>
      request('DELETE', messagePath(conversationId, messageId), DeletedMessagesDto.fromJson),
  },
  chat: {
    send: (chatRequest) => request('POST', '/chat', ChatResponseDto.fromJson, chatRequest),
    upload: (file) => request('POST', '/chat/uploads', AttachmentDto.fromJson, formWith('file', file, file.name)),
    transcribe: (audio) =>
      request('POST', '/chat/transcribe', TranscriptionDto.fromJson, formWith('audio', audio, `voice.${audioExtension(audio.type)}`)),
  },
  support: {
    send: (supportRequest) => requestNothing('POST', '/support', supportRequest),
  },
  telegram: {
    status: () => request('GET', '/telegram', TelegramStatusDto.fromJson),
    connect: () => request('POST', '/telegram/connect', TelegramConnectDto.fromJson),
    update: (settingsRequest) => request('PATCH', '/telegram', TelegramStatusDto.fromJson, settingsRequest),
    disconnect: () => request('DELETE', '/telegram', TelegramStatusDto.fromJson),
    senders: () => request('GET', '/telegram/senders', listOf(SenderSuggestionDto.fromJson)),
  },
  emails: {
    get: (sourceId) => request('GET', `/emails/${encodeURIComponent(sourceId)}`, EmailDetailDto.fromJson),
  },
  subscriptions: {
    list: () => request('GET', '/subscriptions', listOf(SubscriptionDto.fromJson)),
    unsubscribe: (unsubscribeRequest) =>
      request('POST', '/subscriptions/unsubscribe', UnsubscribeResultDto.fromJson, unsubscribeRequest),
  },
  push: {
    status: () => request('GET', '/push', PushStatusDto.fromJson),
    subscribe: (subscribeRequest) => request('POST', '/push/subscriptions', PushStatusDto.fromJson, subscribeRequest),
    unsubscribe: (unsubscribeRequest) =>
      request('POST', '/push/subscriptions/remove', PushStatusDto.fromJson, unsubscribeRequest),
  },
  testers: {
    join: (joinRequest) => requestNothing('POST', '/testers', joinRequest),
  },
  admin: {
    stats: () => request('GET', '/admin/stats', AdminStatsDto.fromJson),
    testers: () => request('GET', '/admin/testers', listOf(TesterRequestDto.fromJson)),
    accept: (requestId, acceptRequest) =>
      request('POST', `/admin/testers/${encodeURIComponent(requestId)}/accept`, TesterRequestDto.fromJson, acceptRequest),
    decline: (requestId) => request('POST', `/admin/testers/${encodeURIComponent(requestId)}/decline`, TesterRequestDto.fromJson),
  },
}
