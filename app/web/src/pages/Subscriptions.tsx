import { useEffect, useState } from 'react'
import { api } from '../api/client'
import type { SubscriptionDto } from '../api/dto/subscriptionDto'
import { UnsubscribeRequestDto } from '../api/dto/subscriptionDto'
import { Spinner } from '../components/Controls'
import { Icon } from '../components/Icon'
import { usePreferences } from '../context/PreferencesContext'

type Note = { kind: 'link'; url: string } | { kind: 'mailto' } | { kind: 'error' }

export function Subscriptions() {
  const { t, lang, num } = usePreferences()
  const [subscriptions, setSubscriptions] = useState<SubscriptionDto[] | null>(null)
  const [loadFailed, setLoadFailed] = useState(false)
  const [workingKey, setWorkingKey] = useState<string | null>(null)
  const [notes, setNotes] = useState<Record<string, Note>>({})

  useEffect(() => {
    api.subscriptions
      .list()
      .then(setSubscriptions)
      .catch(() => setLoadFailed(true))
  }, [])

  const setNote = (key: string, note: Note | null) =>
    setNotes((current) => {
      const next = { ...current }
      if (note) next[key] = note
      else delete next[key]
      return next
    })

  const replace = (updated: SubscriptionDto) =>
    setSubscriptions((list) => list?.map((item) => (item.key === updated.key ? updated : item)) ?? null)

  const unsubscribe = async (subscription: SubscriptionDto) => {
    // A page to open must be opened during the click, or the browser blocks it.
    const tab = subscription.option === 'link' ? window.open('', '_blank') : null
    if (tab) tab.opener = null
    setWorkingKey(subscription.key)
    setNote(subscription.key, null)
    try {
      const result = await api.subscriptions.unsubscribe(new UnsubscribeRequestDto(subscription.accountId, subscription.senderAddress))
      replace(result.subscription)
      if (result.outcome === 'open_link' && result.url) {
        if (tab) tab.location.href = result.url
        setNote(subscription.key, { kind: 'link', url: result.url })
      } else {
        tab?.close()
        if (result.outcome === 'open_mailto' && result.url) {
          window.location.href = result.url
          setNote(subscription.key, { kind: 'mailto' })
        }
      }
    } catch {
      tab?.close()
      setNote(subscription.key, { kind: 'error' })
    } finally {
      setWorkingKey(null)
    }
  }

  const dateFormat = new Intl.DateTimeFormat(lang === 'fr' ? 'fr-FR' : 'en-US', { month: 'short', day: 'numeric' })
  const totalEmails = subscriptions?.reduce((sum, item) => sum + item.emailCount, 0) ?? 0

  return (
    <div className="mx-auto flex w-full max-w-[820px] flex-col gap-5 px-4 pt-12 pb-20 md:px-7">
      <div className="flex flex-col gap-2 pb-3">
        <h1 className="m-0 font-display text-[72px] leading-[0.9] font-normal">{t.subscriptions.title}</h1>
        <p className="m-0 text-[16px] text-sub">{t.subscriptions.lede}</p>
      </div>

      {subscriptions === null && !loadFailed && (
        <p className="flex items-center gap-2 text-[14px] text-muted" role="status">
          <Spinner size={15} />
          {t.subscriptions.loading}
        </p>
      )}
      {loadFailed && <p className="text-[14px] text-danger">{t.subscriptions.failed}</p>}
      {subscriptions?.length === 0 && <p className="text-[14px] text-muted">{t.subscriptions.empty}</p>}

      {subscriptions && subscriptions.length > 0 && (
        <section className="flex flex-col rounded-[20px] border border-line px-6 pt-4 pb-2">
          <span className="pb-3 text-[13px] text-muted">
            {t.subscriptions.summary(num(subscriptions.length), num(totalEmails))}
          </span>
          <ul className="m-0 flex list-none flex-col p-0">
            {subscriptions.map((item) => {
              const note = notes[item.key]
              const working = workingKey === item.key
              return (
                <li key={item.key} className="flex flex-col gap-2 border-t border-line py-3.5">
                  <div className="flex flex-wrap items-center gap-3.5">
                    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-line bg-surface">
                      <Icon name="campaign" size={18} />
                    </span>
                    <div className="flex min-w-0 flex-1 flex-col gap-0.5">
                      <span className="truncate text-[14.5px] font-medium">{item.senderName ?? item.senderAddress}</span>
                      <span className="truncate text-[13px] text-muted">
                        {[
                          item.senderName ? item.senderAddress : null,
                          item.accountLabel,
                          t.subscriptions.emails(num(item.emailCount)),
                          t.subscriptions.last(dateFormat.format(item.lastSentAt)),
                        ]
                          .filter(Boolean)
                          .join(' · ')}
                      </span>
                      {item.lastSubject && <span className="truncate text-[13px] text-sub">{item.lastSubject}</span>}
                    </div>
                    <UnsubscribeControl item={item} working={working} disabled={workingKey !== null} onUnsubscribe={() => void unsubscribe(item)} />
                  </div>
                  {note && (
                    <p className={`m-0 pl-[54px] text-[13px] ${note.kind === 'error' ? 'text-danger' : 'text-muted'}`} role="status">
                      {note.kind === 'error' && t.subscriptions.actionFailed}
                      {note.kind === 'mailto' && t.subscriptions.sendEmail}
                      {note.kind === 'link' && (
                        <>
                          {t.subscriptions.finishOnPage}{' '}
                          <a href={note.url} target="_blank" rel="noopener noreferrer" className="font-medium text-ink underline underline-offset-4">
                            {t.subscriptions.openPage}
                          </a>
                        </>
                      )}
                    </p>
                  )}
                </li>
              )
            })}
          </ul>
        </section>
      )}
    </div>
  )
}

function UnsubscribeControl({
  item,
  working,
  disabled,
  onUnsubscribe,
}: {
  item: SubscriptionDto
  working: boolean
  disabled: boolean
  onUnsubscribe: () => void
}) {
  const { t } = usePreferences()
  if (item.unsubscribedAt) {
    return (
      <span className="flex items-center gap-1.5 rounded-full bg-ok-soft px-2.5 py-1 text-[12px] font-medium text-ok">
        <Icon name="check" size={14} />
        {t.subscriptions.unsubscribed}
      </span>
    )
  }
  if (item.option === 'none') {
    return <span className="text-[12.5px] text-muted">{t.subscriptions.noOption}</span>
  }
  const hint = { one_click: t.subscriptions.oneClickHint, link: t.subscriptions.linkHint, mailto: t.subscriptions.mailtoHint }[item.option]
  return (
    <button
      type="button"
      onClick={onUnsubscribe}
      disabled={disabled}
      title={hint}
      className="flex h-9 items-center gap-2 rounded-full border border-line-strong px-4 text-[13.5px] font-medium text-ink transition-colors hover:bg-surface disabled:opacity-60"
    >
      {working ? <Spinner size={14} /> : <Icon name={item.option === 'one_click' ? 'unsubscribe' : item.option === 'link' ? 'open_in_new' : 'mail'} size={16} />}
      {working ? t.subscriptions.working : t.subscriptions.unsubscribe}
    </button>
  )
}
