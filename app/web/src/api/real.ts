import type { Api } from './types'
import { API_BASE } from './config'
import { ApiContractError, readList } from './json'
import { ApiResponseDto, parseNothing } from './dto/api_response_dto'
import { AccountSummaryDto, ConnectProviderDto, ConnectRedirectDto, ProviderInfoDto } from './dto/account_dto'
import { ChatMessageDto, ChatResponseDto, ConversationDto } from './dto/chat_dto'
import { UsageStatsDto, UserProfileDto } from './dto/user_dto'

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

const listOf =
  <T>(parse: Parser<T>): Parser<T[]> =>
  (json, path) =>
    readList(json, parse, path)

/** Sends a request and turns the response into DTO objects, or throws ApiError. */
async function request<T>(method: string, path: string, parse: Parser<T>, body?: JsonBody): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      credentials: 'same-origin',
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body.toJson()) : undefined,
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
    toggle: (accountId) => request('PATCH', `/accounts/${encodeURIComponent(accountId)}/toggle`, AccountSummaryDto.fromJson),
    connect: (provider) => request('POST', '/accounts/connect', ConnectRedirectDto.fromJson, new ConnectProviderDto(provider)),
  },
  conversations: {
    list: () => request('GET', '/conversations', listOf(ConversationDto.fromJson)),
    create: (createRequest) => request('POST', '/conversations', ConversationDto.fromJson, createRequest),
    messages: (conversationId) =>
      request('GET', `/conversations/${encodeURIComponent(conversationId)}`, listOf(ChatMessageDto.fromJson)),
    delete: (conversationId) => requestNothing('DELETE', `/conversations/${encodeURIComponent(conversationId)}`),
  },
  chat: {
    send: (chatRequest) => request('POST', '/chat', ChatResponseDto.fromJson, chatRequest),
  },
  support: {
    send: (supportRequest) => requestNothing('POST', '/support', supportRequest),
  },
}
