import type { Api } from '../types'
import { readList } from '../json'
import { AccountSummaryDto, ConnectRedirectDto, ProviderInfoDto } from '../dto/accountDto'
import { AdminStatsDto } from '../dto/adminDto'
import { AttachmentDto, ChatMessageDto, ChatResponseDto, ConversationDto, DeletedMessagesDto, TranscriptionDto } from '../dto/chatDto'
import { EmailDetailDto } from '../dto/emailDto'
import { PushStatusDto } from '../dto/pushDto'
import { SubscriptionDto, UnsubscribeResultDto } from '../dto/subscriptionDto'
import { SenderSuggestionDto, TelegramConnectDto, TelegramStatusDto } from '../dto/telegramDto'
import { TesterRequestDto } from '../dto/testerDto'
import { DELETE_CONFIRMATION, UsageStatsDto, UserProfileDto } from '../dto/userDto'
import type { Attachment, ChatMessage, Conversation } from './wireTypes'
import {
  MOCK_ACCOUNTS,
  MOCK_ADMIN_STATS,
  MOCK_ASSISTANT_REPLIES,
  MOCK_CONVERSATIONS,
  MOCK_MESSAGES,
  MOCK_PROVIDERS,
  MOCK_SENDERS,
  MOCK_STATS,
  MOCK_SUBSCRIPTIONS,
  MOCK_TELEGRAM,
  MOCK_TESTER_REQUESTS,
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
const pendingUploads = new Map<string, Attachment>()

function nextAnswer(conversationId: string): ChatMessage {
  const reply = MOCK_ASSISTANT_REPLIES[replyCursor % MOCK_ASSISTANT_REPLIES.length]
  replyCursor += 1
  return {
    id: newId(),
    conversation_id: conversationId,
    direction: 'assistant',
    content: reply.content,
    status: 'sent',
    sources: [...reply.sources],
    created_at: new Date(Date.now() + ANSWER_OFFSET_MS).toISOString(),
  }
}

// Sample data: questions about old mail find nothing in the synced 6 months.
const OLDER_MAIL_RE = /passport|last year|old/i
const MOCK_SYNC_MS = 6000

function notFoundAnswer(conversationId: string): ChatMessage {
  const months = Math.min(...MOCK_ACCOUNTS.filter((a) => a.is_active).map((a) => a.sync_months))
  return {
    id: newId(),
    conversation_id: conversationId,
    direction: 'assistant',
    content: `I couldn't find anything about that in the last ${months} months of your mail. Want me to look further back?`,
    status: 'sent',
    sources: null,
    created_at: new Date(Date.now() + ANSWER_OFFSET_MS).toISOString(),
    sync_offer_months: months < 24 ? months + 6 : null,
  }
}

function findConversation(conversationId: string): Conversation {
  const conversation = conversations.find((c) => c.id === conversationId)
  if (!conversation) throw new Error('Conversation not found')
  return conversation
}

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
    async extendSync(request) {
      await delay(400)
      for (const account of MOCK_ACCOUNTS) {
        if (!account.is_active || account.sync_months >= request.months) continue
        account.sync_months = Math.min(request.months, 24)
        account.is_syncing = true
        setTimeout(() => (account.is_syncing = false), MOCK_SYNC_MS)
      }
      return readList(MOCK_ACCOUNTS, AccountSummaryDto.fromJson)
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
    async editMessage(conversationId, messageId, request) {
      await delay(REPLY_DELAY_MS)
      const conversation = findConversation(conversationId)
      const list = loadMessages(conversationId)
      const index = list.findIndex((m) => m.id === messageId)
      if (index < 0 || list[index].direction !== 'user') throw new Error('Message not found')
      const question = { ...list[index], content: request.content, edited_at: nowIso(), status: 'sent' as const }
      const answer = nextAnswer(conversationId)
      list.splice(index, list.length - index, question, answer)
      conversation.last_modified_at = nowIso()
      return ChatResponseDto.fromJson({ conversation, question, message: answer })
    },
    async deleteMessage(conversationId, messageId) {
      await delay(300)
      const list = loadMessages(conversationId)
      const index = list.findIndex((m) => m.id === messageId)
      if (index < 0) throw new Error('Message not found')
      const count = list[index].direction === 'user' && list[index + 1]?.direction === 'assistant' ? 2 : 1
      const removed = list.splice(index, count)
      return new DeletedMessagesDto(removed.map((m) => m.id))
    },
  },

  chat: {
    async send(request) {
      await delay(REPLY_DELAY_MS)
      const conversation =
        conversations.find((c) => c.id === request.conversationId) ??
        newConversation(request.conversationId ?? newId(), titleFor(request.message))

      const attachments = request.attachmentIds.flatMap((id) => {
        const attachment = pendingUploads.get(id)
        pendingUploads.delete(id)
        return attachment ? [attachment] : []
      })
      const question: ChatMessage = {
        id: newId(),
        conversation_id: conversation.id,
        direction: 'user',
        content: request.message,
        status: 'sent',
        sources: null,
        attachments,
        created_at: nowIso(),
      }
      const answer = OLDER_MAIL_RE.test(request.message) ? notFoundAnswer(conversation.id) : nextAnswer(conversation.id)
      loadMessages(conversation.id).push(question, answer)
      conversation.last_modified_at = nowIso()
      return ChatResponseDto.fromJson({ conversation, question, message: answer })
    },
    async upload(file) {
      await delay(500)
      const attachment: Attachment = {
        id: newId(),
        filename: file.name,
        mime_type: file.type || 'application/octet-stream',
        size_bytes: file.size,
        is_image: file.type.startsWith('image/'),
        url: URL.createObjectURL(file),
      }
      pendingUploads.set(attachment.id, attachment)
      return AttachmentDto.fromJson(attachment)
    },
    async transcribe() {
      await delay(900)
      return new TranscriptionDto('Find the lease documents from last month')
    },
  },

  support: {
    async send() {
      await delay(900)
    },
  },

  telegram: {
    async status() {
      await delay(300)
      return TelegramStatusDto.fromJson(MOCK_TELEGRAM)
    },
    async connect() {
      await delay(400)
      // Sample data: pretend the user finished in Telegram right away.
      Object.assign(MOCK_TELEGRAM, { linked: true, username: 'brenda_enow' })
      return TelegramConnectDto.fromJson({ url: `https://t.me/${MOCK_TELEGRAM.bot_username}?start=sample`, expires_in_seconds: 900 })
    },
    async update(request) {
      await delay(300)
      const change = request.change
      if (change.alertsEnabled !== undefined) MOCK_TELEGRAM.alerts_enabled = change.alertsEnabled
      if (change.alertCategories !== undefined) MOCK_TELEGRAM.alert_categories = [...change.alertCategories]
      if (change.importantSenders !== undefined) MOCK_TELEGRAM.important_senders = [...change.importantSenders]
      if (change.importantTopics !== undefined) MOCK_TELEGRAM.important_topics = [...change.importantTopics]
      if (change.digestEnabled !== undefined) MOCK_TELEGRAM.digest_enabled = change.digestEnabled
      if (change.digestHour !== undefined) MOCK_TELEGRAM.digest_hour = change.digestHour
      if (change.timeZone !== undefined) MOCK_TELEGRAM.time_zone = change.timeZone
      return TelegramStatusDto.fromJson(MOCK_TELEGRAM)
    },
    async disconnect() {
      await delay(300)
      Object.assign(MOCK_TELEGRAM, { linked: false, username: null })
      return TelegramStatusDto.fromJson(MOCK_TELEGRAM)
    },
    async senders() {
      await delay(300)
      return readList(MOCK_SENDERS, SenderSuggestionDto.fromJson)
    },
  },

  emails: {
    async get(sourceId) {
      await delay(350)
      const sources = [...MOCK_MESSAGES('sample'), ...MOCK_ASSISTANT_REPLIES].flatMap((m) => m.sources ?? [])
      const source = sources.find((s) => s.ref_id === sourceId && s.subject) ?? sources.find((s) => s.ref_id === sourceId)
      if (!source) throw new Error('Email not found')
      const isAttachment = source.type === 'attachment'
      return EmailDetailDto.fromJson({
        id: sourceId,
        account_label: source.account_label ?? null,
        subject: source.subject ?? 'Your documents',
        sender: source.sender ?? 'Air Atlas <noreply@airatlas.com>',
        sent_at: nowIso(),
        body: `Hello Brenda,\n\n${source.snippet.replace(/…/g, '')}\n\nThe full details are below. Reply to this email if anything looks wrong.\n\nKind regards,\nThe team`,
        body_format: 'text',
        url: source.url ?? 'https://mail.google.com/mail/u/0/#inbox/sample',
        attachments: isAttachment ? [{ id: sourceId, filename: source.snippet.split(' ')[0], mime_type: 'application/pdf', size_bytes: 182_400 }] : [],
        links: source.type === 'link' && source.url ? [{ url: source.url, domain: new URL(source.url).hostname }] : [],
        focus_attachment_id: isAttachment ? sourceId : null,
      })
    },
  },

  subscriptions: {
    async list() {
      await delay(400)
      return readList(MOCK_SUBSCRIPTIONS, SubscriptionDto.fromJson)
    },
    async unsubscribe(request) {
      await delay(700)
      const subscription = MOCK_SUBSCRIPTIONS.find(
        (s) => s.account_id === request.accountId && s.sender_address === request.senderAddress,
      )
      if (!subscription) throw new Error('No mailing list from this sender')
      subscription.unsubscribed_at = nowIso()
      const outcome = { one_click: 'unsubscribed', link: 'open_link', mailto: 'open_mailto', none: 'unsubscribed' }[subscription.option]
      const url = { one_click: null, link: 'https://example.com/unsubscribe', mailto: 'mailto:leave@example.com', none: null }[subscription.option]
      return UnsubscribeResultDto.fromJson({ outcome, url, subscription })
    },
  },
  push: {
    async status() {
      await delay(200)
      // Sample data has no server keys: the switch explains push is not set up.
      return PushStatusDto.fromJson({ available: false, public_key: null, devices: 0 })
    },
    async subscribe() {
      throw new Error('Push notifications are not set up in sample-data mode')
    },
    async unsubscribe() {
      return PushStatusDto.fromJson({ available: false, public_key: null, devices: 0 })
    },
  },
  testers: {
    async join(request) {
      await delay(500)
      const json = request.toJson() as { name: string; email: string; motivation: string | null }
      MOCK_TESTER_REQUESTS.unshift({ id: newId(), ...json, status: 'pending', created_at: nowIso(), decided_at: null, notified_at: null })
    },
  },
  admin: {
    async stats() {
      await delay(300)
      return AdminStatsDto.fromJson({
        ...MOCK_ADMIN_STATS,
        pending_tester_requests: MOCK_TESTER_REQUESTS.filter((item) => item.status === 'pending').length,
      })
    },
    async testers() {
      await delay(300)
      return readList(MOCK_TESTER_REQUESTS, TesterRequestDto.fromJson)
    },
    async accept(requestId) {
      await delay(600)
      const item = MOCK_TESTER_REQUESTS.find((entry) => entry.id === requestId)
      if (!item) throw new Error('Join request not found')
      Object.assign(item, { status: 'accepted', decided_at: nowIso(), notified_at: nowIso() })
      return TesterRequestDto.fromJson(item)
    },
    async decline(requestId) {
      await delay(400)
      const item = MOCK_TESTER_REQUESTS.find((entry) => entry.id === requestId)
      if (!item) throw new Error('Join request not found')
      Object.assign(item, { status: 'declined', decided_at: nowIso() })
      return TesterRequestDto.fromJson(item)
    },
  },
}
