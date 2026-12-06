import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useParams } from 'react-router-dom'
import type { SourceDto } from '../api/dto/chatDto'
import { useChat } from '../context/ChatContext'
import { EmailPanelContext } from '../context/EmailPanelContext'
import { usePreferences } from '../context/PreferencesContext'
import { ChatMessage } from '../components/ChatMessage'
import { ConversationInput } from '../components/ConversationInput'
import { EmailPanel } from '../components/EmailPanel'
import { Icon } from '../components/Icon'
import { BotAvatar } from '../components/Logo'
import { SyncingEnvelope } from '../components/SyncingEnvelope'

export function Chat() {
  const { conversationId } = useParams()
  const chat = useChat()
  const { t } = usePreferences()
  const scrollRef = useRef<HTMLDivElement>(null)
  const [openSource, setOpenSource] = useState<SourceDto | null>(null)
  const closePanel = useCallback(() => setOpenSource(null), [])
  const panel = useMemo(() => ({ openSource, open: setOpenSource, close: closePanel }), [openSource, closePanel])

  useEffect(() => {
    if (conversationId && conversationId !== chat.activeConversationId) {
      void chat.selectConversation(conversationId)
    }
  }, [conversationId]) // eslint-disable-line react-hooks/exhaustive-deps

  // An email opened from one chat does not follow you into another.
  useEffect(closePanel, [chat.activeConversationId, closePanel])

  const activeMessages = chat.activeConversationId ? chat.messagesByConversation[chat.activeConversationId] : null
  const isEmpty = !activeMessages || activeMessages.length === 0

  useEffect(() => {
    const el = scrollRef.current
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' })
  }, [activeMessages, chat.streaming])

  return (
    <EmailPanelContext.Provider value={panel}>
      <div className="flex min-h-0 flex-1">
        <div className="flex min-h-0 min-w-0 flex-1 flex-col">
          <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-8 md:px-7">
            <div className="mx-auto flex w-full max-w-[760px] flex-col gap-6">
              {chat.isSyncing && !chat.indexing && !chat.searchingBack && <SyncingBanner />}
              {chat.indexing ? (
                <IndexingState />
              ) : isEmpty ? (
                <EmptyState onSuggestion={(s) => void chat.sendMessage(s)} />
              ) : (
                <>
                  {activeMessages?.map((m, i) => (
                    <ChatMessage key={m.id} message={m} isLast={!chat.streaming && i === activeMessages.length - 1} />
                  ))}
                  {chat.streaming && <Thinking />}
                </>
              )}
            </div>
          </div>

          <div className="bg-page pt-2">
            <ConversationInput
              onSend={(text, attachments) => void chat.sendMessage(text, attachments)}
              disabled={chat.streaming || chat.indexing}
              placeholder={isEmpty ? t.chat.ask : t.chat.askFollowUp}
              footnote={t.chat.disclaimer}
            />
          </div>
        </div>
        {openSource && <EmailPanel key={openSource.refId} source={openSource} onClose={closePanel} />}
      </div>
    </EmailPanelContext.Provider>
  )
}

function SyncingBanner() {
  const { t } = usePreferences()
  return (
    <div className="sticky top-0 z-10 flex items-center gap-3 self-center rounded-full border border-line bg-raised py-1.5 pr-4 pl-2 shadow-sm" role="status">
      <SyncingEnvelope size={36} className="shrink-0 text-ink" />
      <div className="flex min-w-0 flex-col">
        <span className="text-[13.5px] font-medium">{t.chat.syncingTitle}</span>
        <span className="text-[12.5px] text-muted">{t.chat.syncingBody}</span>
      </div>
    </div>
  )
}

function IndexingState() {
  const { t } = usePreferences()
  return (
    <div className="flex min-h-[50vh] flex-col items-center justify-center gap-6 text-center">
      <div className="flex w-full max-w-[560px] items-center gap-3.5 rounded-2xl border border-line bg-surface px-[18px] py-3.5 text-left">
        <SyncingEnvelope size={44} className="flex-none text-ink" />
        <div className="flex min-w-0 flex-1 flex-col gap-2">
          <span className="text-[13.5px] font-medium">{t.chat.indexingTitle}</span>
          <div className="h-1 overflow-hidden rounded-full bg-line">
            <div className="h-full w-1/2 animate-pulse rounded-full bg-ink" />
          </div>
        </div>
      </div>
      <p className="m-0 max-w-[420px] text-[15px] leading-relaxed text-sub">{t.chat.indexingBody}</p>
    </div>
  )
}

function EmptyState({ onSuggestion }: { onSuggestion: (s: string) => void }) {
  const { t } = usePreferences()
  return (
    <div className="flex min-h-[55vh] flex-col items-center justify-center gap-7 text-center">
      <h2 className="m-0 max-w-[760px] font-display text-[clamp(52px,6vw,88px)] leading-[0.9] font-normal text-balance">
        {t.chat.hello}
      </h2>
      <p className="m-0 max-w-[520px] text-[16px] leading-relaxed text-sub">{t.chat.lede}</p>
      <div className="grid w-full grid-cols-[repeat(auto-fit,minmax(min(300px,100%),1fr))] gap-2.5">
        {t.chat.suggestions.map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => onSuggestion(s)}
            className="flex items-center justify-between gap-3 rounded-[14px] border border-line bg-raised px-4 py-3.5 text-left text-[14px] text-ink transition-colors hover:border-line-strong hover:bg-surface"
          >
            {s}
            <Icon name="arrow_forward" size={16} className="shrink-0 text-muted" />
          </button>
        ))}
      </div>
    </div>
  )
}

function Thinking() {
  const { t } = usePreferences()
  return (
    <div className="flex items-center gap-3.5">
      <BotAvatar size={30} />
      <span className="flex items-center gap-1.5 text-[14px] text-muted" role="status">
        {t.chat.thinking}
        {[0, 1, 2].map((i) => (
          <span
            key={i}
            className="h-1.5 w-1.5 animate-bounce rounded-full bg-accent"
            style={{ animationDelay: `${i * 0.15}s` }}
          />
        ))}
      </span>
    </div>
  )
}
