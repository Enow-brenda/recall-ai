import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api/client'
import type { SourceDto } from '../api/dto/chatDto'
import type { EmailDetailDto } from '../api/dto/emailDto'
import { usePreferences } from '../context/PreferencesContext'
import { Icon } from './Icon'
import { Spinner } from './Controls'
import { formatFileSize, fullMessageTime } from './messageTime'

type LoadState = { status: 'loading' } | { status: 'error' } | { status: 'ready'; email: EmailDetailDto }

/**
 * The whole email behind a chat source, read beside the conversation
 * (full screen on phones). HTML mail is shown in a sandboxed frame with
 * scripts off; links in it open in a new tab.
 */
export function EmailPanel({ source, onClose }: { source: SourceDto; onClose: () => void }) {
  const { t, lang } = usePreferences()
  const [state, setState] = useState<LoadState>({ status: 'loading' })
  const closeRef = useRef<HTMLButtonElement>(null)

  const load = useCallback(() => {
    let cancelled = false
    setState({ status: 'loading' })
    api.emails
      .get(source.refId)
      .then((email) => !cancelled && setState({ status: 'ready', email }))
      .catch(() => !cancelled && setState({ status: 'error' }))
    return () => {
      cancelled = true
    }
  }, [source.refId])

  useEffect(load, [load])

  useEffect(() => {
    closeRef.current?.focus()
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const email = state.status === 'ready' ? state.email : null
  const subject = email?.subject ?? source.subject ?? t.chat.email
  const gmailUrl = email?.url ?? source.url

  return (
    <aside
      aria-label={subject}
      className="fixed inset-0 z-40 flex flex-col bg-page md:static md:z-auto md:w-[min(46%,640px)] md:min-w-[360px] md:shrink-0 md:border-l md:border-line"
    >
      <header className="flex items-start gap-2 border-b border-line px-5 py-4">
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <span className="text-[11px] font-semibold tracking-[0.08em] text-muted uppercase">{t.chat.email}</span>
          <h2 className="m-0 text-[17px] leading-snug font-semibold break-words">{subject}</h2>
        </div>
        {gmailUrl && (
          <a
            href={gmailUrl}
            target="_blank"
            rel="noreferrer"
            title={t.chat.open}
            aria-label={t.chat.open}
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-muted transition-colors hover:bg-surface hover:text-ink"
          >
            <Icon name="open_in_new" size={18} />
          </a>
        )}
        <button
          ref={closeRef}
          type="button"
          onClick={onClose}
          title={t.chat.closeEmail}
          aria-label={t.chat.closeEmail}
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-muted transition-colors hover:bg-surface hover:text-ink"
        >
          <Icon name="close" size={20} />
        </button>
      </header>

      {state.status === 'loading' && (
        <div className="flex flex-1 items-center justify-center gap-2.5 text-[14px] text-muted" role="status">
          <Spinner size={18} />
          {t.chat.emailLoading}
        </div>
      )}

      {state.status === 'error' && (
        <div className="flex flex-1 flex-col items-center justify-center gap-3 px-6 text-center">
          <p className="m-0 flex items-center gap-1.5 text-[14px] text-danger">
            <Icon name="error" size={16} />
            {t.chat.emailFailed}
          </p>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={load}
              className="flex h-9 items-center rounded-full border border-line-strong px-4 text-[13.5px] font-medium text-ink transition-colors hover:bg-surface"
            >
              {t.chat.emailRetry}
            </button>
            {gmailUrl && (
              <a
                href={gmailUrl}
                target="_blank"
                rel="noreferrer"
                className="flex h-9 items-center gap-1.5 rounded-full bg-inv px-4 text-[13.5px] font-semibold text-on-inv"
              >
                {t.chat.open}
                <Icon name="open_in_new" size={14} />
              </a>
            )}
          </div>
        </div>
      )}

      {email && (
        <div className="flex min-h-0 flex-1 flex-col overflow-y-auto">
          <dl className="m-0 flex flex-col gap-1 border-b border-line px-5 py-3.5 text-[13.5px]">
            {email.sender && <dd className="m-0 font-medium break-words text-ink">{email.sender}</dd>}
            <dd className="m-0 text-muted">
              <time dateTime={email.sentAt.toISOString()}>{fullMessageTime(email.sentAt, lang)}</time>
              {email.accountLabel && (
                <span>
                  {' · '}
                  {t.chat.emailTo} {email.accountLabel}
                </span>
              )}
            </dd>
          </dl>

          {email.attachments.length > 0 && (
            <section className="flex flex-col gap-2 border-b border-line px-5 py-3.5">
              <span className="text-[11px] font-semibold tracking-[0.08em] text-muted uppercase">{t.chat.emailAttachments}</span>
              <ul className="m-0 flex list-none flex-wrap gap-2 p-0">
                {email.attachments.map((a) => (
                  <li
                    key={a.id}
                    className={`flex max-w-full items-center gap-2 rounded-xl border px-3 py-2 text-[13px] ${
                      a.id === email.focusAttachmentId ? 'border-accent bg-accent-soft text-accent-soft-ink' : 'border-line bg-raised'
                    }`}
                  >
                    <Icon name={a.mimeType === 'application/pdf' ? 'picture_as_pdf' : 'description'} size={16} />
                    <span className="truncate font-medium">{a.filename}</span>
                    {a.sizeBytes !== null && <span className="shrink-0 text-muted">{formatFileSize(a.sizeBytes)}</span>}
                  </li>
                ))}
              </ul>
            </section>
          )}

          <EmailBody email={email} emptyLabel={t.chat.emailEmpty} />

          {email.links.length > 0 && (
            <section className="flex flex-col gap-2 border-t border-line px-5 py-3.5">
              <span className="text-[11px] font-semibold tracking-[0.08em] text-muted uppercase">{t.chat.emailLinks}</span>
              <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
                {uniqueLinks(email).map((link) => (
                  <li key={link.url} className="min-w-0">
                    <a
                      href={link.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex max-w-full items-center gap-1 text-[13px] text-accent-text"
                    >
                      <span className="truncate">{link.url}</span>
                      <Icon name="open_in_new" size={13} className="shrink-0" />
                    </a>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
      )}
    </aside>
  )
}

function uniqueLinks(email: EmailDetailDto) {
  const seen = new Set<string>()
  return email.links.filter((link) => !seen.has(link.url) && seen.add(link.url))
}

function EmailBody({ email, emptyLabel }: { email: EmailDetailDto; emptyLabel: string }) {
  if (!email.body.trim()) {
    return <p className="m-0 px-5 py-5 text-[14px] text-muted">{emptyLabel}</p>
  }
  if (email.bodyFormat === 'html') return <HtmlBody html={email.body} />
  return (
    <div className="px-5 py-5 text-[14.5px] leading-relaxed break-words whitespace-pre-wrap text-ink">{email.body}</div>
  )
}

// Scripts and forms stay off (no allow-scripts), so same-origin only lets the
// page measure the frame's height. Links open in a new tab.
const HTML_SANDBOX = 'allow-same-origin allow-popups allow-popups-to-escape-sandbox'
const HTML_FRAME_HEAD =
  '<meta charset="utf-8"><base target="_blank">' +
  '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src https: data: cid:; style-src \'unsafe-inline\'; font-src https: data:">' +
  '<style>html,body{margin:0;padding:16px 20px;background:#fff;color:#1a1a1a;font:14px/1.55 system-ui,sans-serif;word-wrap:break-word}img{max-width:100%;height:auto}table{max-width:100%}</style>'

function HtmlBody({ html }: { html: string }) {
  const frameRef = useRef<HTMLIFrameElement>(null)
  const [height, setHeight] = useState(400)

  // Grow the frame to its content so the panel scrolls as one page.
  const fit = () => {
    const doc = frameRef.current?.contentDocument
    if (doc?.documentElement) setHeight(Math.max(200, doc.documentElement.scrollHeight))
  }

  return (
    <div className="bg-white">
      <iframe
        ref={frameRef}
        title="email"
        sandbox={HTML_SANDBOX}
        srcDoc={HTML_FRAME_HEAD + html}
        onLoad={fit}
        style={{ height }}
        className="block w-full border-0"
      />
    </div>
  )
}
