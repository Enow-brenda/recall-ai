import { useEffect, useRef, useState } from 'react'
import type { ComponentPropsWithoutRef, KeyboardEvent, ReactNode } from 'react'
import Markdown from 'react-markdown'
import type { AttachmentDto, ChatMessageDto, SourceDto } from '../api/dto/chatDto'
import { useChat } from '../context/ChatContext'
import { useEmailPanel } from '../context/EmailPanelContext'
import { usePreferences } from '../context/PreferencesContext'
import { BotAvatar } from './Logo'
import { Icon } from './Icon'
import { Spinner } from './Controls'
import { SyncingEnvelope } from './SyncingEnvelope'
import { DeleteMessageModal } from './modals/DeleteMessageModal'
import { formatFileSize, fullMessageTime, shortMessageTime } from './messageTime'

interface ChatMessageProps {
  message: ChatMessageDto
  /** The newest answer keeps its actions visible; others show them on hover. */
  isLast?: boolean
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

export function ChatMessage({ message, isLast = false }: ChatMessageProps) {
  const { t } = usePreferences()
  const chat = useChat()
  const [editing, setEditing] = useState(false)
  const [editDraft, setEditDraft] = useState<string | null>(null)
  const [editError, setEditError] = useState<string | null>(null)
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [deleteBusy, setDeleteBusy] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const isUser = message.direction === 'user'
  const hasError = message.status === 'error'
  const isPending = message.status === 'pending'
  const content = message.content ?? ''
  const busy = chat.streaming

  const confirmDelete = async () => {
    setDeleteBusy(true)
    setDeleteError(null)
    try {
      await chat.deleteMessage(message.id)
      setDeleteOpen(false)
    } catch {
      setDeleteError(t.chat.deleteFailed)
    } finally {
      setDeleteBusy(false)
    }
  }

  const saveEdit = async (content: string) => {
    setEditing(false)
    setEditError(null)
    try {
      await chat.editMessage(message.id, content)
      setEditDraft(null)
    } catch {
      // The chat is restored; reopen the editor with the text that was typed.
      setEditDraft(content)
      setEditError(t.chat.editFailed)
      setEditing(true)
    }
  }

  const deleteModal = (
    <DeleteMessageModal
      open={deleteOpen}
      isQuestion={isUser}
      busy={deleteBusy}
      error={deleteError}
      onConfirm={() => void confirmDelete()}
      onClose={() => setDeleteOpen(false)}
    />
  )

  if (isUser) {
    if (editing) {
      return (
        <EditQuestion
          message={message}
          initialValue={editDraft ?? message.content}
          error={editError}
          onCancel={() => {
            setEditing(false)
            setEditDraft(null)
            setEditError(null)
          }}
          onSave={(content) => void saveEdit(content)}
        />
      )
    }
    return (
      <div className="group flex flex-col items-end gap-1.5">
        {message.attachments.length > 0 && <AttachmentList attachments={message.attachments} align="end" />}
        {content.trim() && (
          <div
            className={`max-w-[85%] rounded-[20px] bg-surface px-[18px] py-3 text-[15px] leading-relaxed break-words whitespace-pre-wrap text-ink ${
              isPending ? 'opacity-70' : ''
            }`}
          >
            {content}
          </div>
        )}
        {hasError && (
          <p className="m-0 flex items-center gap-1.5 text-[13px] text-danger">
            <Icon name="error" size={15} />
            {t.chat.failed}
            <button
              type="button"
              onClick={() => void chat.resendMessage(message.id)}
              disabled={busy}
              className="ml-1 font-medium underline underline-offset-2 disabled:opacity-60"
            >
              {t.chat.resend}
            </button>
          </p>
        )}
        <ActionBar alwaysVisible={hasError}>
          <MessageTime message={message} />
          {content.trim() && <CopyButton text={content} />}
          {!isPending && !hasError && (
            <ActionButton icon="edit" label={t.chat.edit} onClick={() => setEditing(true)} disabled={busy} />
          )}
          {!isPending && (
            <ActionButton icon="delete" label={t.chat.delete} onClick={() => setDeleteOpen(true)} disabled={busy} />
          )}
        </ActionBar>
        {deleteModal}
      </div>
    )
  }

  const body = content.trim() ? numberCitations(content) : t.chat.noResponse
  const sources = message.sources

  return (
    <div className="group flex items-start gap-3.5">
      <BotAvatar size={30} />
      <div className="flex min-w-0 flex-1 flex-col gap-3.5 pt-0.5">
        <div className="answer text-[15.5px] leading-[1.7] text-ink">
          <Markdown components={{ code: CitationOrCode }}>{body}</Markdown>
        </div>

        {sources.length > 0 && (
          <>
            <span className="text-[11px] font-semibold tracking-[0.08em] text-muted uppercase">{t.chat.sources}</span>
            <div className="grid grid-cols-[repeat(auto-fit,minmax(220px,1fr))] gap-2.5">
              {sources.map((s, i) => (
                <SourceCard key={`${s.refId}-${i}`} index={i} source={s} />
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

        {message.syncOfferMonths !== null && isLast && <SearchBackOffer answerId={message.id} months={message.syncOfferMonths} />}

        <ActionBar alwaysVisible={isLast} align="start">
          {content.trim() && <CopyButton text={content.replace(CITE_RE, '')} />}
          <ActionButton icon="refresh" label={t.chat.retry} onClick={() => void chat.retryAnswer(message.id)} disabled={busy} />
          <ActionButton icon="delete" label={t.chat.delete} onClick={() => setDeleteOpen(true)} disabled={busy} />
          <MessageTime message={message} />
        </ActionBar>
      </div>
      {deleteModal}
    </div>
  )
}

/** Nothing was found in the synced months: offer to sync further back and ask again. */
function SearchBackOffer({ answerId, months }: { answerId: string; months: number }) {
  const { t } = usePreferences()
  const chat = useChat()
  const [failed, setFailed] = useState(false)
  const period = t.chat.period(months)

  if (chat.searchingBack?.answerId === answerId) {
    return (
      <p className="m-0 flex items-center gap-3 rounded-2xl border border-line bg-surface px-3.5 py-2.5 text-[13.5px] text-sub" role="status">
        <SyncingEnvelope size={34} className="shrink-0 text-ink" />
        {t.chat.searchingBack(period)}
      </p>
    )
  }

  const start = async () => {
    setFailed(false)
    try {
      await chat.searchFurtherBack(answerId, months)
    } catch {
      setFailed(true)
    }
  }

  return (
    <div className="flex flex-col items-start gap-2">
      <button
        type="button"
        onClick={() => void start()}
        disabled={chat.streaming || chat.searchingBack !== null}
        className="flex h-[38px] items-center gap-2 rounded-full bg-accent px-4 text-[13.5px] font-semibold text-on-accent transition-colors hover:bg-accent-hover disabled:opacity-60"
      >
        <Icon name="history" size={17} />
        {t.chat.searchBack(period)}
      </button>
      {failed && (
        <p className="m-0 flex items-center gap-1.5 text-[13px] text-danger">
          <Icon name="error" size={15} />
          {t.chat.searchBackFailed}
        </p>
      )}
    </div>
  )
}

function ActionBar({
  children,
  alwaysVisible = false,
  align = 'end',
}: {
  children: ReactNode
  alwaysVisible?: boolean
  align?: 'start' | 'end'
}) {
  // Always shown on touch screens; on larger screens it appears on hover or keyboard focus.
  const visibility = alwaysVisible
    ? ''
    : 'md:opacity-0 md:transition-opacity md:group-hover:opacity-100 md:group-focus-within:opacity-100'
  return (
    <div className={`-mx-1.5 flex items-center gap-0.5 ${align === 'end' ? 'justify-end' : 'justify-start'} ${visibility}`}>
      {children}
    </div>
  )
}

function ActionButton({
  icon,
  label,
  onClick,
  disabled = false,
}: {
  icon: string
  label: string
  onClick: () => void
  disabled?: boolean
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      aria-label={label}
      title={label}
      className="flex h-8 w-8 items-center justify-center rounded-lg text-muted transition-colors hover:bg-surface hover:text-ink disabled:cursor-not-allowed disabled:opacity-40"
    >
      <Icon name={icon} size={16} />
    </button>
  )
}

function CopyButton({ text }: { text: string }) {
  const { t } = usePreferences()
  const [copied, setCopied] = useState(false)
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1500)
    } catch {
      /* clipboard unavailable */
    }
  }
  return <ActionButton icon={copied ? 'check' : 'content_copy'} label={copied ? t.chat.copied : t.chat.copy} onClick={() => void copy()} />
}

function MessageTime({ message }: { message: ChatMessageDto }) {
  const { t, lang } = usePreferences()
  return (
    <time
      dateTime={message.createdAt.toISOString()}
      title={fullMessageTime(message.createdAt, lang)}
      className="px-1.5 text-[12px] whitespace-nowrap text-muted tabular-nums"
    >
      {shortMessageTime(message.createdAt, lang, t.chat.yesterday)}
      {message.editedAt && (
        <span title={fullMessageTime(message.editedAt, lang)}> · {t.chat.edited}</span>
      )}
    </time>
  )
}

function EditQuestion({
  message,
  initialValue,
  error,
  onCancel,
  onSave,
}: {
  message: ChatMessageDto
  initialValue: string
  error: string | null
  onCancel: () => void
  onSave: (content: string) => void
}) {
  const { t } = usePreferences()
  const [value, setValue] = useState(initialValue)
  const ref = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    el.focus()
    el.setSelectionRange(el.value.length, el.value.length)
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 320)}px`
  }, [])

  const unchanged = value.trim() === message.content.trim()
  const canSave = !unchanged && (value.trim().length > 0 || message.attachments.length > 0)

  const save = () => {
    if (canSave) onSave(value.trim())
  }

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Escape') onCancel()
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      save()
    }
  }

  return (
    <div className="ml-auto flex w-full max-w-[85%] flex-col gap-2.5 rounded-[20px] border border-line-strong bg-raised p-3.5">
      {message.attachments.length > 0 && <AttachmentList attachments={message.attachments} align="start" />}
      <label htmlFor={`edit-${message.id}`} className="sr-only">{t.chat.edit}</label>
      <textarea
        id={`edit-${message.id}`}
        ref={ref}
        value={value}
        onChange={(e) => {
          setValue(e.target.value)
          e.target.style.height = 'auto'
          e.target.style.height = `${Math.min(e.target.scrollHeight, 320)}px`
        }}
        onKeyDown={onKeyDown}
        rows={1}
        className="min-h-[44px] w-full resize-none bg-transparent px-1 text-[15px] leading-relaxed text-ink outline-none"
      />
      {error && <p className="m-0 text-[13px] text-danger">{error}</p>}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="flex items-center gap-1.5 text-[12px] text-muted">
          <Icon name="info" size={14} />
          {t.chat.editHint}
        </span>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={onCancel}
            className="flex h-9 items-center rounded-full border border-line-strong px-4 text-[13.5px] font-medium text-ink transition-colors hover:bg-surface"
          >
            {t.chat.cancel}
          </button>
          <button
            type="button"
            onClick={save}
            disabled={!canSave}
            className="flex h-9 items-center gap-1.5 rounded-full bg-inv px-4 text-[13.5px] font-semibold text-on-inv disabled:cursor-not-allowed disabled:opacity-40"
          >
            {t.chat.save}
          </button>
        </div>
      </div>
    </div>
  )
}

export function AttachmentList({
  attachments,
  align,
  onRemove,
  uploading = [],
}: {
  attachments: AttachmentDto[]
  align: 'start' | 'end'
  onRemove?: (id: string) => void
  uploading?: string[]
}) {
  return (
    <div className={`flex max-w-full flex-wrap gap-2 ${align === 'end' ? 'justify-end' : 'justify-start'}`}>
      {attachments.map((a) => (
        <AttachmentTile key={a.id} attachment={a} onRemove={onRemove} />
      ))}
      {uploading.map((name, i) => (
        <div
          key={`up-${i}`}
          className="flex h-[60px] w-[180px] items-center gap-2.5 rounded-xl border border-line bg-raised px-3 text-[13px] text-muted"
        >
          <Spinner size={16} />
          <span className="truncate">{name}</span>
        </div>
      ))}
    </div>
  )
}

function AttachmentTile({ attachment, onRemove }: { attachment: AttachmentDto; onRemove?: (id: string) => void }) {
  const { t } = usePreferences()
  const remove = onRemove && (
    <button
      type="button"
      onClick={() => onRemove(attachment.id)}
      aria-label={`${t.chat.removeAttachment} ${attachment.filename}`}
      title={t.chat.removeAttachment}
      className="absolute -top-1.5 -right-1.5 flex h-5 w-5 items-center justify-center rounded-full border border-line bg-raised text-muted shadow-sm hover:text-ink"
    >
      <Icon name="close" size={13} />
    </button>
  )

  if (attachment.isImage) {
    return (
      <div className="relative">
        <a href={attachment.url} target="_blank" rel="noreferrer" title={attachment.filename} className="block">
          <img
            src={attachment.url}
            alt={attachment.filename}
            className="h-[60px] w-[60px] rounded-xl border border-line object-cover sm:h-[120px] sm:w-[120px]"
            loading="lazy"
          />
        </a>
        {remove}
      </div>
    )
  }
  const extension = attachment.filename.split('.').pop()?.toUpperCase() ?? ''
  return (
    <div className="relative">
      <a
        href={attachment.url}
        target="_blank"
        rel="noreferrer"
        title={attachment.filename}
        className="flex h-[60px] w-[200px] items-center gap-2.5 rounded-xl border border-line bg-raised px-3 text-left transition-colors hover:border-line-strong"
      >
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-accent-soft text-accent-soft-ink">
          <Icon name={attachment.mimeType === 'application/pdf' ? 'picture_as_pdf' : 'description'} size={18} />
        </span>
        <span className="flex min-w-0 flex-col">
          <span className="truncate text-[13px] font-medium text-ink">{attachment.filename}</span>
          <span className="text-[11.5px] text-muted">
            {extension} · {formatFileSize(attachment.sizeBytes)}
          </span>
        </span>
      </a>
      {remove}
    </div>
  )
}

function SourceCard({ index, source }: { index: number; source: SourceDto }) {
  const { t } = usePreferences()
  const panel = useEmailPanel()
  const kind = source.type === 'attachment' ? t.chat.attachment : source.type === 'link' ? t.chat.link : t.chat.email
  const title =
    source.subject ??
    (source.type === 'link' && source.url ? hostname(source.url) : source.snippet.slice(0, 80))
  const meta = [source.sender, source.accountLabel].filter(Boolean).join(' · ')
  const canRead = panel !== null && source.type !== 'link'
  const isOpen = canRead && panel.openSource?.refId === source.refId

  const toggle = () => (isOpen ? panel?.close() : panel?.open(source))

  return (
    // The whole card opens the email beside the chat; the <> button does the same for keyboards.
    <div
      onClick={canRead ? toggle : undefined}
      className={`flex min-w-0 flex-col gap-1 rounded-[14px] border bg-raised px-4 py-3.5 transition-colors ${
        isOpen ? 'border-accent' : 'border-line'
      } ${canRead ? `cursor-pointer hover:bg-surface ${isOpen ? '' : 'hover:border-line-strong'}` : ''}`}
      title={source.snippet}
    >
      <span className="flex items-center gap-2 text-[12px] text-muted">
        <span className="font-mono text-accent-text">{index + 1}</span>
        {kind}
        {canRead && (
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation()
              toggle()
            }}
            title={t.chat.readHereHint}
            aria-label={t.chat.readHere}
            aria-pressed={isOpen}
            className={`-my-1 -mr-1.5 ml-auto flex h-7 w-7 items-center justify-center rounded-md transition-colors hover:bg-line hover:text-ink ${
              isOpen ? 'text-accent-text' : 'text-muted'
            }`}
          >
            <Icon name="code" size={17} />
          </button>
        )}
      </span>
      <span className="truncate text-[14px] font-semibold">{title}</span>
      {meta && <span className="truncate text-[13px] text-muted">{meta}</span>}
      {source.url && (
        <a
          href={source.url}
          target="_blank"
          rel="noreferrer"
          onClick={(e) => e.stopPropagation()}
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
