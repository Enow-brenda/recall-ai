import { useState } from 'react'
import type { ComponentPropsWithoutRef } from 'react'
import Markdown from 'react-markdown'
import type { ChatMessage as ChatMessageType, Source } from '../api/types'
import { usePreferences } from '../context/PreferencesContext'
import { BotAvatar } from './Logo'
import { Icon } from './Icon'

interface ChatMessageProps {
  message: ChatMessageType
}

const CITE_RE = /\[(\d+)\]/g
const CITE_PREFIX = 'cite:'

// The backend lists sources in the order their [n] markers first appear, so
// renumbering markers by first appearance makes chip k point at source k.
function numberCitations(text: string): string {
  const order = new Map<string, number>()
  return text.replace(CITE_RE, (_, n: string) => {
    if (!order.has(n)) order.set(n, order.size + 1)
    return `\`${CITE_PREFIX}${order.get(n)}\``
  })
}

function CitationOrCode({ children, node: _node, ...rest }: ComponentPropsWithoutRef<'code'> & { node?: unknown }) {
  const text = String(children ?? '')
  if (text.startsWith(CITE_PREFIX)) {
    return (
      <span className="mx-0.5 rounded-md bg-accent-soft px-1.5 py-px align-[1px] font-mono text-[12px] text-accent-soft-ink">
        {text.slice(CITE_PREFIX.length)}
      </span>
    )
  }
  return (
    <code className="rounded bg-surface px-1 font-mono text-[0.9em]" {...rest}>
      {children}
    </code>
  )
}

export function ChatMessage({ message }: ChatMessageProps) {
  const { t } = usePreferences()
  const [copied, setCopied] = useState(false)
  const isUser = message.direction === 'user'
  const hasError = message.status === 'error'
  const content = message.content ?? ''

  if (isUser) {
    return (
      <div className="flex items-end justify-end gap-2">
        {hasError && <Icon name="error" size={16} className="text-danger" title={t.chat.failed} />}
        <div className="max-w-[80%] rounded-[20px_20px_6px_20px] bg-inv px-[18px] py-3 text-[15px] leading-normal whitespace-pre-wrap text-on-inv">
          {content}
        </div>
      </div>
    )
  }

  const body = content.trim() ? numberCitations(content) : t.chat.noResponse
  const sources = message.sources ?? []

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(content.replace(CITE_RE, ''))
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1500)
    } catch {
      /* clipboard unavailable */
    }
  }

  return (
    <div className="flex items-start gap-3.5">
      <BotAvatar />
      <div className="flex min-w-0 flex-1 flex-col gap-3.5">
        <div className="answer text-[15.5px] leading-[1.7] text-ink">
          <Markdown components={{ code: CitationOrCode }}>{body}</Markdown>
        </div>

        {sources.length > 0 && (
          <>
            <span className="text-[11px] font-semibold tracking-[0.08em] text-muted uppercase">{t.chat.sources}</span>
            <div className="grid grid-cols-[repeat(auto-fit,minmax(220px,1fr))] gap-2.5">
              {sources.map((s, i) => (
                <SourceCard key={`${s.ref_id}-${i}`} index={i} source={s} />
              ))}
            </div>
          </>
        )}

        {hasError && (
          <p className="m-0 flex items-center gap-1.5 rounded-xl bg-danger-soft px-3 py-2 text-[13px] text-danger">
            <Icon name="error" size={15} />
            {t.chat.failed}
          </p>
        )}

        {content.trim() && (
          <div className="flex gap-1.5">
            <button
              type="button"
              onClick={() => void copy()}
              aria-label={t.chat.copy}
              title={copied ? t.chat.copied : t.chat.copy}
              className="flex h-8 w-8 items-center justify-center rounded-full text-muted transition-colors hover:bg-surface hover:text-ink"
            >
              <Icon name={copied ? 'check' : 'content_copy'} size={15} />
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

function SourceCard({ index, source }: { index: number; source: Source }) {
  const { t } = usePreferences()
  const kind = source.type === 'attachment' ? t.chat.attachment : source.type === 'link' ? t.chat.link : t.chat.email
  const title =
    source.subject ??
    (source.type === 'link' && source.url ? hostname(source.url) : source.snippet.slice(0, 80))
  const meta = [source.sender, source.account_label].filter(Boolean).join(' · ')

  return (
    <div className="flex min-w-0 flex-col gap-1 rounded-[14px] border border-line bg-raised px-4 py-3.5" title={source.snippet}>
      <span className="flex items-center gap-2 text-[12px] text-muted">
        <span className="font-mono text-accent-text">{index + 1}</span>
        {kind}
      </span>
      <span className="truncate text-[14px] font-semibold">{title}</span>
      {meta && <span className="truncate text-[13px] text-muted">{meta}</span>}
      {source.url && (
        <a
          href={source.url}
          target="_blank"
          rel="noreferrer"
          className="mt-1.5 inline-flex items-center gap-1 self-start text-[13px] font-medium text-accent-text"
        >
          {source.type === 'link' ? t.chat.openLink : t.chat.open}
          <Icon name="open_in_new" size={13} />
        </a>
      )}
    </div>
  )
}

function hostname(url: string): string {
  try {
    return new URL(url).hostname
  } catch {
    return url
  }
}
