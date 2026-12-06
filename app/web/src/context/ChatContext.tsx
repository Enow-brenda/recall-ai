import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useReducer,
  useRef,
  useState,
} from 'react'
import type { ReactNode } from 'react'
import { ExtendSyncDto } from '../api/dto/accountDto'
import type { AccountSummaryDto } from '../api/dto/accountDto'
import {
  ChatMessageDto,
  ChatRequestDto,
  ConversationDto,
  CreateConversationDto,
  EditMessageDto,
} from '../api/dto/chatDto'
import type { AttachmentDto } from '../api/dto/chatDto'
import { api } from '../api/client'

const SYNC_POLL_MS = 4000 // while a sync runs
const IDLE_POLL_MS = 60_000 // to notice scheduled syncs
const SEARCH_BACK_TIMEOUT_MS = 15 * 60_000

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))
const anySyncing = (accounts: AccountSummaryDto[]) => accounts.some((a) => a.isActive && a.isSyncing)

/** An answer that found nothing, being asked again once older mail is synced. */
export interface SearchingBack {
  answerId: string
  months: number
}

interface ChatState {
  conversations: ConversationDto[]
  accounts: AccountSummaryDto[]
  messagesByConversation: Record<string, ChatMessageDto[]>
  activeConversationId: string | null
  streaming: boolean
  indexing: boolean
}

type ChatAction =
  | { type: 'accounts/replace'; accounts: AccountSummaryDto[] }
  | { type: 'accounts/toggle'; account: AccountSummaryDto }
  | { type: 'conversations/set'; conversations: ConversationDto[] }
  | { type: 'conversation/select'; id: string; messages: ChatMessageDto[] }
  | { type: 'conversation/new'; conversation: ConversationDto }
  | { type: 'conversation/delete'; id: string }
  | { type: 'message/user'; conversationId: string; message: ChatMessageDto }
  | { type: 'message/answered'; conversation: ConversationDto; replaceId: string; question: ChatMessageDto; message: ChatMessageDto }
  | { type: 'messages/set'; conversationId: string; messages: ChatMessageDto[] }
  | { type: 'messages/remove'; conversationId: string; ids: string[] }
  | { type: 'message/error'; conversationId: string; messageId: string }
  | { type: 'stream/start' }
  | { type: 'stream/stop' }
  | { type: 'indexing/done' }

const initialState: ChatState = {
  conversations: [],
  accounts: [],
  messagesByConversation: {},
  activeConversationId: null,
  streaming: false,
  indexing: true,
}

const sortByRecent = (list: ConversationDto[]) =>
  [...list].sort((a, b) => b.lastModifiedAt.getTime() - a.lastModifiedAt.getTime())

function upsertConversation(
  conversations: ConversationDto[],
  conv: ConversationDto,
): ConversationDto[] {
  const exists = conversations.some((c) => c.id === conv.id)
  const next = exists
    ? conversations.map((c) => (c.id === conv.id ? conv : c))
    : [...conversations, conv]
  return sortByRecent(next)
}

function reducer(state: ChatState, action: ChatAction): ChatState {
  switch (action.type) {
    case 'accounts/replace':
      return { ...state, accounts: action.accounts }
    case 'accounts/toggle':
      return {
        ...state,
        accounts: state.accounts.map((a) =>
          a.id === action.account.id ? action.account : a,
        ),
      }
    case 'conversations/set':
      return { ...state, conversations: sortByRecent(action.conversations) }
    case 'conversation/select':
      return {
        ...state,
        activeConversationId: action.id,
        messagesByConversation: {
          ...state.messagesByConversation,
          [action.id]: action.messages,
        },
      }
    case 'conversation/new':
      return {
        ...state,
        conversations: upsertConversation(state.conversations, action.conversation),
        activeConversationId: action.conversation.id,
        messagesByConversation: {
          ...state.messagesByConversation,
          [action.conversation.id]: [],
        },
      }
    case 'conversation/delete': {
      const { [action.id]: _removed, ...rest } = state.messagesByConversation
      return {
        ...state,
        conversations: state.conversations.filter((c) => c.id !== action.id),
        messagesByConversation: rest,
        activeConversationId:
          state.activeConversationId === action.id ? null : state.activeConversationId,
      }
    }
    case 'message/user': {
      const list = state.messagesByConversation[action.conversationId] ?? []
      return {
        ...state,
        messagesByConversation: {
          ...state.messagesByConversation,
          [action.conversationId]: [...list, action.message],
        },
      }
    }
    case 'message/answered': {
      // The question (local or edited) is swapped for the stored one; anything
      // after it is dropped (an edit re-answers from that point) and the reply follows.
      const conversationId = action.message.conversationId
      const list = state.messagesByConversation[conversationId] ?? []
      const index = list.findIndex((m) => m.id === action.replaceId)
      const before = index >= 0 ? list.slice(0, index) : list
      return {
        ...state,
        conversations: upsertConversation(state.conversations, action.conversation),
        messagesByConversation: {
          ...state.messagesByConversation,
          [conversationId]: [...before, action.question, action.message],
        },
      }
    }
    case 'messages/set':
      return {
        ...state,
        messagesByConversation: { ...state.messagesByConversation, [action.conversationId]: action.messages },
      }
    case 'messages/remove': {
      const list = state.messagesByConversation[action.conversationId] ?? []
      return {
        ...state,
        messagesByConversation: {
          ...state.messagesByConversation,
          [action.conversationId]: list.filter((m) => !action.ids.includes(m.id)),
        },
      }
    }
    case 'message/error': {
      const { conversationId, messageId } = action
      const list = state.messagesByConversation[conversationId] ?? []
      const msgIndex = list.findIndex((m) => m.id === messageId)
      if (msgIndex >= 0) {
        const updated = [...list]
        updated[msgIndex] = updated[msgIndex].withStatus('error')
        return {
          ...state,
          messagesByConversation: {
            ...state.messagesByConversation,
            [conversationId]: updated,
          },
        }
      }
      return { ...state }
    }
    case 'stream/start':
      return { ...state, streaming: true }
    case 'stream/stop':
      return { ...state, streaming: false }
    case 'indexing/done':
      return { ...state, indexing: false }
  }
}

interface ChatContextValue extends ChatState {
  togglingAccountId: string | null
  /** Some searched inbox is syncing right now. */
  isSyncing: boolean
  searchingBack: SearchingBack | null
  creatingConversation: boolean
  selectingConversationId: string | null
  refreshAccounts: () => Promise<void>
  refreshConversations: () => Promise<void>
  selectConversation: (id: string) => Promise<void>
  newChat: () => Promise<void>
  deleteConversation: (id: string) => Promise<void>
  toggleAccount: (id: string, checked: boolean) => Promise<void>
  sendMessage: (content: string, attachments?: AttachmentDto[]) => Promise<void>
  /** New text for a question; Recall answers again. Throws (and restores the chat) on failure. */
  editMessage: (messageId: string, content: string) => Promise<void>
  /** Asks the question before this answer again. */
  retryAnswer: (answerId: string) => Promise<void>
  /** Sends a question that failed again. */
  resendMessage: (messageId: string) => Promise<void>
  /** Deletes a message; a question takes its answer with it. */
  deleteMessage: (messageId: string) => Promise<void>
  /** Syncs `months` back, then asks the question before this answer again. Throws if the sync could not start. */
  searchFurtherBack: (answerId: string, months: number) => Promise<void>
}

const ChatContext = createContext<ChatContextValue | null>(null)

export function ChatProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, initialState)
  const stateRef = useRef(state)
  stateRef.current = state
  const [togglingAccountId, setTogglingAccountId] = useState<string | null>(null)
  const [creatingConversation, setCreatingConversation] = useState(false)
  const [selectingConversationId, setSelectingConversationId] = useState<string | null>(null)
  const [searchingBack, setSearchingBack] = useState<SearchingBack | null>(null)
  const isSyncing = anySyncing(state.accounts)

  const refreshAccounts = useCallback(async () => {
    const accounts = await api.accounts.list()
    dispatch({ type: 'accounts/replace', accounts })
  }, [])

  const refreshConversations = useCallback(async () => {
    const conversations = await api.conversations.list()
    dispatch({ type: 'conversations/set', conversations })
  }, [])

  const selectConversation = useCallback(async (id: string) => {
    setSelectingConversationId(id)
    try {
      const messages = await api.conversations.messages(id)
      dispatch({ type: 'conversation/select', id, messages })
    } finally {
      setSelectingConversationId(null)
    }
  }, [])

  const newChat = useCallback(async () => {
    setCreatingConversation(true)
    try {
      const conversation = await api.conversations.create(new CreateConversationDto())
      dispatch({ type: 'conversation/new', conversation })
    } finally {
      setCreatingConversation(false)
    }
  }, [])

  const deleteConversation = useCallback(async (id: string) => {
    await api.conversations.delete(id)
    dispatch({ type: 'conversation/delete', id })
  }, [])

  const toggleAccount = useCallback(async (id: string, _checked: boolean) => {
    setTogglingAccountId(id)
    try {
      const account = await api.accounts.toggle(id)
      dispatch({ type: 'accounts/toggle', account })
    } finally {
      setTogglingAccountId(null)
    }
  }, [])

  const sendMessage = useCallback(async (content: string, attachments: AttachmentDto[] = []) => {
    const current = stateRef.current
    let conversationId = current.activeConversationId

    if (!conversationId) {
      const conversation = await api.conversations.create(new CreateConversationDto())
      dispatch({ type: 'conversation/new', conversation })
      conversationId = conversation.id
    }

    const question = ChatMessageDto.pendingQuestion(conversationId, content, attachments)
    const messageId = question.id
    dispatch({ type: 'message/user', conversationId, message: question })
    dispatch({ type: 'stream/start' })
    try {
      const res = await api.chat.send(
        new ChatRequestDto(content, conversationId, null, attachments.map((a) => a.id)),
      )
      dispatch({ type: 'message/answered', conversation: res.conversation, replaceId: messageId, question: res.question, message: res.message })
    } catch {
      dispatch({ type: 'message/error', conversationId, messageId })
    } finally {
      dispatch({ type: 'stream/stop' })
    }
  }, [])

  const editMessage = useCallback(async (messageId: string, content: string) => {
    const conversationId = stateRef.current.activeConversationId
    if (!conversationId) return
    const before = stateRef.current.messagesByConversation[conversationId] ?? []
    const index = before.findIndex((m) => m.id === messageId)
    if (index < 0) return

    // Show the edited question at once, without the turns it replaces.
    dispatch({ type: 'messages/set', conversationId, messages: [...before.slice(0, index), before[index].withEdit(content)] })
    dispatch({ type: 'stream/start' })
    try {
      const res = await api.conversations.editMessage(conversationId, messageId, new EditMessageDto(content))
      dispatch({ type: 'message/answered', conversation: res.conversation, replaceId: messageId, question: res.question, message: res.message })
    } catch (error) {
      dispatch({ type: 'messages/set', conversationId, messages: before })
      throw error
    } finally {
      dispatch({ type: 'stream/stop' })
    }
  }, [])

  const retryAnswer = useCallback(
    async (answerId: string) => {
      const conversationId = stateRef.current.activeConversationId
      if (!conversationId) return
      const list = stateRef.current.messagesByConversation[conversationId] ?? []
      const index = list.findIndex((m) => m.id === answerId)
      const question = list
        .slice(0, Math.max(index, 0))
        .reverse()
        .find((m) => m.isFromUser())
      if (question) await editMessage(question.id, question.content)
    },
    [editMessage],
  )

  const resendMessage = useCallback(
    async (messageId: string) => {
      const conversationId = stateRef.current.activeConversationId
      if (!conversationId) return
      const message = (stateRef.current.messagesByConversation[conversationId] ?? []).find((m) => m.id === messageId)
      if (!message) return
      dispatch({ type: 'messages/remove', conversationId, ids: [messageId] })
      await sendMessage(message.content, message.attachments)
    },
    [sendMessage],
  )

  const deleteMessage = useCallback(async (messageId: string) => {
    const conversationId = stateRef.current.activeConversationId
    if (!conversationId) return
    const message = (stateRef.current.messagesByConversation[conversationId] ?? []).find((m) => m.id === messageId)
    if (!message) return
    if (message.isLocal()) {
      // Never reached the server.
      dispatch({ type: 'messages/remove', conversationId, ids: [messageId] })
      return
    }
    const res = await api.conversations.deleteMessage(conversationId, messageId)
    dispatch({ type: 'messages/remove', conversationId, ids: res.deletedIds })
  }, [])

  const searchFurtherBack = useCallback(
    async (answerId: string, months: number) => {
      const accounts = await api.accounts.extendSync(new ExtendSyncDto(months))
      dispatch({ type: 'accounts/replace', accounts })
      setSearchingBack({ answerId, months })
      try {
        const giveUpAt = Date.now() + SEARCH_BACK_TIMEOUT_MS
        let syncing = anySyncing(accounts)
        while (syncing && Date.now() < giveUpAt) {
          await sleep(SYNC_POLL_MS)
          const latest = await api.accounts.list()
          dispatch({ type: 'accounts/replace', accounts: latest })
          syncing = anySyncing(latest)
        }
      } finally {
        setSearchingBack(null)
      }
      await retryAnswer(answerId)
    },
    [retryAnswer],
  )

  // Keep the sync state fresh: often while mail is syncing, now and then otherwise.
  useEffect(() => {
    const timer = setInterval(() => void refreshAccounts().catch(() => undefined), isSyncing ? SYNC_POLL_MS : IDLE_POLL_MS)
    return () => clearInterval(timer)
  }, [isSyncing, refreshAccounts])

  // First-run bootstrap
  useEffect(() => {
    let cancelled = false
    void (async () => {
      const [conversations, accounts] = await Promise.all([
        api.conversations.list(),
        api.accounts.list(),
      ])
      if (cancelled) return
      dispatch({ type: 'conversations/set', conversations })
      dispatch({ type: 'accounts/replace', accounts })
    })()
    const timer = setTimeout(() => dispatch({ type: 'indexing/done' }), 2400)
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [])

  const activeMessages =
    (state.activeConversationId &&
      state.messagesByConversation[state.activeConversationId]) ||
    null

  const value = useMemo<ChatContextValue>(
    () => ({
      ...state,
      activeMessages,
      togglingAccountId,
      isSyncing,
      searchingBack,
      creatingConversation,
      selectingConversationId,
      refreshAccounts,
      refreshConversations,
      selectConversation,
      newChat,
      deleteConversation,
      toggleAccount,
      sendMessage,
      editMessage,
      retryAnswer,
      resendMessage,
      deleteMessage,
      searchFurtherBack,
    }),
    [
      state,
      activeMessages,
      togglingAccountId,
      isSyncing,
      searchingBack,
      creatingConversation,
      selectingConversationId,
      refreshAccounts,
      refreshConversations,
      selectConversation,
      newChat,
      deleteConversation,
      toggleAccount,
      sendMessage,
      editMessage,
      retryAnswer,
      resendMessage,
      deleteMessage,
      searchFurtherBack,
    ],
  )

  return <ChatContext.Provider value={value}>{children}</ChatContext.Provider>
}

export function useChat(): ChatContextValue {
  const ctx = useContext(ChatContext)
  if (!ctx) throw new Error('useChat must be used within ChatProvider')
  return ctx
}