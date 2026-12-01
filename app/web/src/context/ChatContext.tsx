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
import type { AccountSummaryDto } from '../api/dto/account_dto'
import { ChatMessageDto, ChatRequestDto, ConversationDto, CreateConversationDto } from '../api/dto/chat_dto'
import { api } from '../api/client'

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
  | { type: 'message/assistant'; conversation: ConversationDto; message: ChatMessageDto }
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
    case 'message/assistant': {
      const list = state.messagesByConversation[action.message.conversationId] ?? []
      return {
        ...state,
        conversations: upsertConversation(state.conversations, action.conversation),
        messagesByConversation: {
          ...state.messagesByConversation,
          [action.message.conversationId]: [...list, action.message],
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
  creatingConversation: boolean
  selectingConversationId: string | null
  refreshAccounts: () => Promise<void>
  refreshConversations: () => Promise<void>
  selectConversation: (id: string) => Promise<void>
  newChat: () => Promise<void>
  deleteConversation: (id: string) => Promise<void>
  toggleAccount: (id: string, checked: boolean) => Promise<void>
  sendMessage: (content: string) => Promise<void>
}

const ChatContext = createContext<ChatContextValue | null>(null)

export function ChatProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, initialState)
  const stateRef = useRef(state)
  stateRef.current = state
  const [togglingAccountId, setTogglingAccountId] = useState<string | null>(null)
  const [creatingConversation, setCreatingConversation] = useState(false)
  const [selectingConversationId, setSelectingConversationId] = useState<string | null>(null)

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

  const sendMessage = useCallback(async (content: string) => {
    const current = stateRef.current
    let conversationId = current.activeConversationId

    if (!conversationId) {
      const conversation = await api.conversations.create(new CreateConversationDto())
      dispatch({ type: 'conversation/new', conversation })
      conversationId = conversation.id
    }

    const question = ChatMessageDto.pendingQuestion(conversationId, content)
    const messageId = question.id
    dispatch({ type: 'message/user', conversationId, message: question })
    dispatch({ type: 'stream/start' })
    try {
      const res = await api.chat.send(new ChatRequestDto(content, conversationId))
      dispatch({ type: 'message/assistant', conversation: res.conversation, message: res.message })
    } catch {
      dispatch({ type: 'message/error', conversationId, messageId })
    } finally {
      dispatch({ type: 'stream/stop' })
    }
  }, [])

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
      creatingConversation,
      selectingConversationId,
      refreshAccounts,
      refreshConversations,
      selectConversation,
      newChat,
      deleteConversation,
      toggleAccount,
      sendMessage,
    }),
    [
      state,
      activeMessages,
      togglingAccountId,
      creatingConversation,
      selectingConversationId,
      refreshAccounts,
      refreshConversations,
      selectConversation,
      newChat,
      deleteConversation,
      toggleAccount,
      sendMessage,
    ],
  )

  return <ChatContext.Provider value={value}>{children}</ChatContext.Provider>
}

export function useChat(): ChatContextValue {
  const ctx = useContext(ChatContext)
  if (!ctx) throw new Error('useChat must be used within ChatProvider')
  return ctx
}