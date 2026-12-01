import type { Api } from '../types'
import { readList } from '../json'
import { AccountSummaryDto, ConnectRedirectDto, ProviderInfoDto } from '../dto/account_dto'
import { ChatMessageDto, ChatResponseDto, ConversationDto } from '../dto/chat_dto'
import { DELETE_CONFIRMATION, UsageStatsDto, UserProfileDto } from '../dto/user_dto'
import type { ChatMessage, Conversation } from './wire_types'
import {
  MOCK_ACCOUNTS,
  MOCK_ASSISTANT_REPLIES,
  MOCK_CONVERSATIONS,
  MOCK_MESSAGES,
  MOCK_PROVIDERS,
  MOCK_STATS,
  MOCK_USER,
} from './data'

// Sample-data mode: keeps raw server-shaped JSON in memory and returns it
// through the same DTO parsing as real responses.

const DEFAULT_TITLE = 'New chat'
const TITLE_MAX_CHARS = 42
const REPLY_DELAY_MS = 1400
const ANSWER_OFFSET_MS = 2000

const delay = (ms = 450) => new Promise((resolve) => setTimeout(resolve, ms + Math.random() * 400))
const newId = () => `mock_${Math.random().toString(36).slice(2, 10)}`
const nowIso = () => new Date().toISOString()

let replyCursor = 0
const conversations: Conversation[] = [...MOCK_CONVERSATIONS]
const messagesByConversation = new Map<string, ChatMessage[]>()

function loadMessages(conversationId: string): ChatMessage[] {
  let list = messagesByConversation.get(conversationId)
  if (!list) {
    list = MOCK_MESSAGES(conversationId)
    messagesByConversation.set(conversationId, list)
  }
  return list
}

function titleFor(content: string): string {
  return content.length > TITLE_MAX_CHARS ? content.slice(0, TITLE_MAX_CHARS).trimEnd() + '…' : content
}

function newConversation(id: string, title: string): Conversation {
  const conversation = { id, title, started_at: nowIso(), last_modified_at: nowIso() }
  conversations.unshift(conversation)
  messagesByConversation.set(conversation.id, [])
  return conversation
}

export const mockApi: Api = {
  auth: {
    async logout() {
      await delay(250)
    },
  },

  users: {
    async profile() {
      await delay(300)
      return UserProfileDto.fromJson(MOCK_USER)
    },
    async stats() {
      await delay(350)
      return UsageStatsDto.fromJson(MOCK_STATS)
    },
    async delete(request) {
      await delay(500)
      if (request.confirm !== DELETE_CONFIRMATION) {
        throw new Error(`Confirmation string does not match '${DELETE_CONFIRMATION}'`)
      }
      conversations.splice(0, conversations.length)
      messagesByConversation.clear()
    },
  },

  accounts: {
    async providers() {
      await delay(250)
      return readList(MOCK_PROVIDERS, ProviderInfoDto.fromJson)
    },
    async list() {
      await delay(300)
      return readList(MOCK_ACCOUNTS, AccountSummaryDto.fromJson)
    },
    async sync() {
      await delay(400)
    },
    async toggle(accountId) {
      await delay(500)
      const account = MOCK_ACCOUNTS.find((a) => a.id === accountId)
      if (!account) throw new Error('Account not found')
      account.is_active = !account.is_active
      return AccountSummaryDto.fromJson(account)
    },
    async connect() {
      await delay(400)
      return ConnectRedirectDto.fromJson({ redirect_url: '/auth/callback' })
    },
  },

  conversations: {
    async list() {
      await delay(400)
      const sorted = [...conversations].sort((a, b) => +new Date(b.last_modified_at) - +new Date(a.last_modified_at))
      return readList(sorted, ConversationDto.fromJson)
    },
    async create(request) {
      await delay(400)
      return ConversationDto.fromJson(newConversation(newId(), request.title ?? DEFAULT_TITLE))
    },
    async messages(conversationId) {
      await delay(350)
      return readList(loadMessages(conversationId), ChatMessageDto.fromJson)
    },
    async delete(conversationId) {
      await delay(300)
      const index = conversations.findIndex((c) => c.id === conversationId)
      if (index >= 0) conversations.splice(index, 1)
      messagesByConversation.delete(conversationId)
    },
  },

  chat: {
    async send(request) {
      await delay(REPLY_DELAY_MS)
      const conversation =
        conversations.find((c) => c.id === request.conversationId) ??
        newConversation(request.conversationId ?? newId(), titleFor(request.message))

      const reply = MOCK_ASSISTANT_REPLIES[replyCursor % MOCK_ASSISTANT_REPLIES.length]
      replyCursor += 1
      const question: ChatMessage = {
        id: newId(),
        conversation_id: conversation.id,
        direction: 'user',
        content: request.message,
        status: 'sent',
        sources: null,
        created_at: nowIso(),
      }
      const answer: ChatMessage = {
        id: newId(),
        conversation_id: conversation.id,
        direction: 'assistant',
        content: reply.content,
        status: 'sent',
        sources: [...reply.sources],
        created_at: new Date(Date.now() + ANSWER_OFFSET_MS).toISOString(),
      }
      loadMessages(conversation.id).push(question, answer)
      conversation.last_modified_at = nowIso()
      return ChatResponseDto.fromJson({ conversation, message: answer })
    },
  },

  support: {
    async send() {
      await delay(900)
    },
  },
}
