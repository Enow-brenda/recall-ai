/**
 * Raw JSON shapes exactly as the server sends them (snake_case). Used only by
 * the sample-data mode, which feeds this JSON through the same DTO parsing as
 * real responses. The app itself only ever works with the DTO classes.
 */
export type UUID = string
export type ISOString = string

export interface ApiResponse<T> {
  success: boolean
  status_code: number
  message: string
  data: T | null
  errors?: string | null
  pagination?: Pagination | null
}

export interface Pagination {
  page: number
  page_size: number
  total_items: number
  total_pages: number
}

/* ------------------------------------------------------------------ */
/* Users                                                               */
/* ------------------------------------------------------------------ */

export interface PlanInfo {
  id: UUID
  name: string
  max_daily_queries: number
  memory_limit_gb: number
}

export interface UserProfile {
  id: UUID
  name: string | null
  primary_email: string
  profile_picture_url: string | null
  plan: PlanInfo
  plan_usage: number
  last_plan_reset: ISOString
  created_at: ISOString
  is_admin?: boolean
}

export interface UsageStats {
  emails_indexed: number
  attachments: number
  links: number
  conversations: number
  messages_sent: number
  quota_used: number
  quota_limit: number
  storage_used: number
}

/* ------------------------------------------------------------------ */
/* Accounts & providers                                                */
/* ------------------------------------------------------------------ */

export interface ProviderInfo {
  key: string
  display_name: string
  auth_type: string
  is_active: boolean
}

export interface AccountSummary {
  id: UUID
  provider_key: string
  provider_display_name: string
  account_identifier: string
  display_label: string
  is_active: boolean
  connected_at: ISOString
  sync_months: number
  synced_since: ISOString | null
  is_syncing: boolean
  sync_error: string | null
}

/* ------------------------------------------------------------------ */
/* Conversations & chat                                                */
/* ------------------------------------------------------------------ */

export interface Conversation {
  id: UUID
  title: string
  started_at: ISOString
  last_modified_at: ISOString
}

export type MessageDirection = 'user' | 'assistant'
export type MessageStatus = 'pending' | 'sent' | 'error'

/** A single cited source pinned to an assistant answer. */
export interface Source {
  type: 'email' | 'attachment' | 'link'
  ref_id: UUID
  account_label?: string
  subject?: string
  sender?: string
  snippet: string
  url?: string
}

export interface Attachment {
  id: UUID
  filename: string
  mime_type: string
  size_bytes: number
  is_image: boolean
  url: string
}

export interface ChatMessage {
  id: UUID
  conversation_id: UUID
  direction: MessageDirection
  content: string
  status: MessageStatus
  sources: Source[] | null
  attachments?: Attachment[]
  created_at: ISOString
  edited_at?: ISOString | null
  sync_offer_months?: number | null
}

export interface ChatRequest {
  conversation_id?: UUID
  message: string
  account_ids?: UUID[]
  attachment_ids?: UUID[]
}

export interface ChatResponse {
  conversation: Conversation
  question: ChatMessage
  message: ChatMessage
}

/* ------------------------------------------------------------------ */
/* Telegram and subscriptions                                          */
/* ------------------------------------------------------------------ */

export interface TelegramStatus {
  available: boolean
  linked: boolean
  username: string | null
  alerts_enabled: boolean
  alert_categories: string[]
  important_senders: string[]
  important_topics: string[]
  digest_enabled: boolean
  digest_hour: number
  time_zone: string
  bot_username: string | null
}

export interface Subscription {
  account_id: UUID
  account_label: string | null
  sender_address: string
  sender_name: string | null
  email_count: number
  last_subject: string | null
  last_sent_at: ISOString
  option: 'one_click' | 'link' | 'mailto' | 'none'
  unsubscribed_at: ISOString | null
}

/* ------------------------------------------------------------------ */
/* Test team and admin                                                 */
/* ------------------------------------------------------------------ */

export interface TesterRequest {
  id: UUID
  name: string
  email: string
  motivation: string | null
  status: 'pending' | 'accepted' | 'declined'
  created_at: ISOString
  decided_at: ISOString | null
  notified_at: ISOString | null
}

export interface AdminStats {
  total_users: number
  new_users_today: number
  active_users_today: number
  messages_today: number
  tokens_today: number
  tokens_total: number
  pending_tester_requests: number
  days: { day: string; messages: number; tokens: number }[]
}
