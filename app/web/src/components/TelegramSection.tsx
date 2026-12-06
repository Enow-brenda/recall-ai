import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api/client'
import type { AlertCategory, TelegramConnectDto, TelegramSettingsChange, TelegramStatusDto } from '../api/dto/telegramDto'
import { ALERT_CATEGORIES, TelegramSettingsDto } from '../api/dto/telegramDto'
import { usePreferences } from '../context/PreferencesContext'
import { Spinner } from './Controls'
import { AlertInterests } from './AlertInterests'
import { Icon } from './Icon'
import { ToggleSwitch } from './ToggleSwitch'

const POLL_INTERVAL_MS = 3000
const MS_PER_SECOND = 1000
const HOURS = Array.from({ length: 24 }, (_, hour) => hour)

/** The browser's IANA time zone, so the digest arrives at the user's own hour. */
function browserTimeZone(): string | undefined {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || undefined
  } catch {
    return undefined
  }
}

/** Settings section: link a Telegram chat, switch important-mail alerts and the daily digest, disconnect. */
export function TelegramSection() {
  const { t } = usePreferences()
  const [status, setStatus] = useState<TelegramStatusDto | null>(null)
  const [pending, setPending] = useState<TelegramConnectDto | null>(null)
  const [expired, setExpired] = useState(false)
  const [busy, setBusy] = useState<'connect' | 'alerts' | 'categories' | 'digest' | 'disconnect' | null>(null)
  const [error, setError] = useState(false)
  const pollTimer = useRef<number | null>(null)

  const stopPolling = useCallback(() => {
    if (pollTimer.current !== null) window.clearInterval(pollTimer.current)
    pollTimer.current = null
  }, [])

  useEffect(() => {
    api.telegram.status().then(setStatus).catch(() => setStatus(null))
    return stopPolling
  }, [stopPolling])

  /** Checks every few seconds whether the user pressed Start in Telegram. */
  const waitForLink = (link: TelegramConnectDto) => {
    stopPolling()
    const expiresAt = Date.now() + link.expiresInSeconds * MS_PER_SECOND
    pollTimer.current = window.setInterval(() => {
      if (Date.now() > expiresAt) {
        stopPolling()
        setPending(null)
        setExpired(true)
        return
      }
      api.telegram
        .status()
        .then((next) => {
          if (next.linked) {
            stopPolling()
            setPending(null)
            setStatus(next)
          }
        })
        .catch(() => undefined)
    }, POLL_INTERVAL_MS)
  }

  const connect = async () => {
    // Open the tab now, while the click still counts, then point it at Telegram.
    const tab = window.open('', '_blank')
    if (tab) tab.opener = null
    setBusy('connect')
    setError(false)
    setExpired(false)
    try {
      const link = await api.telegram.connect()
      if (tab) tab.location.href = link.url
      setPending(link)
      waitForLink(link)
    } catch {
      tab?.close()
      setError(true)
    } finally {
      setBusy(null)
    }
  }

  const setAlerts = async (enabled: boolean) => {
    setBusy('alerts')
    setError(false)
    try {
      setStatus(await api.telegram.update(new TelegramSettingsDto({ alertsEnabled: enabled })))
    } catch {
      setError(true)
    } finally {
      setBusy(null)
    }
  }

  const toggleCategory = async (category: AlertCategory) => {
    if (!status) return
    const chosen = status.alertCategories
    const next = chosen.includes(category) ? chosen.filter((c) => c !== category) : [...chosen, category]
    if (next.length === 0) return // at least one; switch alerts off instead
    setBusy('categories')
    setError(false)
    try {
      setStatus(await api.telegram.update(new TelegramSettingsDto({ alertCategories: next })))
    } catch {
      setError(true)
    } finally {
      setBusy(null)
    }
  }

  const saveInterests = async (change: TelegramSettingsChange) => {
    setBusy('categories')
    setError(false)
    try {
      setStatus(await api.telegram.update(new TelegramSettingsDto(change)))
    } catch {
      setError(true)
    } finally {
      setBusy(null)
    }
  }

  /** Every digest change also sends the browser's time zone, so the hour means the user's own. */
  const saveDigest = async (change: TelegramSettingsChange) => {
    setBusy('digest')
    setError(false)
    try {
      setStatus(await api.telegram.update(new TelegramSettingsDto({ ...change, timeZone: browserTimeZone() })))
    } catch {
      setError(true)
    } finally {
      setBusy(null)
    }
  }

  const disconnect = async () => {
    setBusy('disconnect')
    setError(false)
    try {
      setStatus(await api.telegram.disconnect())
    } catch {
      setError(true)
    } finally {
      setBusy(null)
    }
  }

  if (!status?.available) return null

  return (
    <section className="flex flex-col gap-4 rounded-[20px] border border-line p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="m-0 flex items-center gap-2 text-[17px] font-semibold">
          <Icon name="send" size={18} />
          {t.settings.telegram}
        </h2>
        {status.linked && (
          <button
            type="button"
            onClick={() => void disconnect()}
            disabled={busy !== null}
            className="flex h-10 items-center gap-2 rounded-full border border-line-strong px-[18px] text-[14px] font-medium text-ink transition-colors hover:bg-surface disabled:opacity-60"
          >
            {busy === 'disconnect' && <Spinner size={15} />}
            {t.settings.telegramDisconnect}
          </button>
        )}
      </div>

      {status.linked ? (
        <>
          <p className="m-0 text-[14px] text-sub">
            {status.username ? t.settings.telegramConnectedAs(`@${status.username}`) : t.settings.telegramConnectedChat}
          </p>
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-4">
            <div className="flex max-w-[520px] flex-col gap-0.5">
              <span className="text-[14.5px] font-medium">{t.settings.telegramAlerts}</span>
              <span className="text-[13px] text-muted">{t.settings.telegramAlertsHint}</span>
            </div>
            <ToggleSwitch
              checked={status.alertsEnabled}
              busy={busy === 'alerts'}
              disabled={busy !== null}
              onChange={(enabled) => void setAlerts(enabled)}
              label={t.settings.telegramAlerts}
            />
          </div>
          {status.alertsEnabled && (
            <fieldset className="m-0 flex flex-col gap-3 border-0 border-t border-line p-0 pt-4" aria-busy={busy === 'categories' || undefined}>
              <legend className="contents">
                <span className="text-[14.5px] font-medium">{t.settings.telegramCategories}</span>
              </legend>
              <span className="-mt-2 text-[13px] text-muted">{t.settings.telegramCategoriesHint}</span>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                {ALERT_CATEGORIES.map((category) => {
                  const checked = status.alertCategories.includes(category)
                  const lastOne = checked && status.alertCategories.length === 1
                  return (
                    <label
                      key={category}
                      className={`flex cursor-pointer items-start gap-3 rounded-2xl border p-3 transition-colors ${
                        checked ? 'border-accent bg-surface' : 'border-line hover:bg-surface'
                      } ${busy !== null || lastOne ? 'cursor-default' : ''}`}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        disabled={busy !== null || lastOne}
                        onChange={() => void toggleCategory(category)}
                        className="mt-0.5 h-4 w-4 shrink-0 accent-[var(--color-accent)]"
                      />
                      <span className="flex min-w-0 flex-col gap-0.5">
                        <span className="text-[14px] font-medium">{t.settings.telegramCategoryNames[category]}</span>
                        <span className="text-[12.5px] text-muted">{t.settings.telegramCategoryHints[category]}</span>
                      </span>
                    </label>
                  )
                })}
              </div>
            </fieldset>
          )}
          {status.alertsEnabled && <AlertInterests status={status} disabled={busy !== null} onSave={saveInterests} />}
          <div className="flex flex-col gap-3 border-t border-line pt-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex max-w-[520px] flex-col gap-0.5">
                <span className="text-[14.5px] font-medium">{t.settings.telegramDigest}</span>
                <span className="text-[13px] text-muted">{t.settings.telegramDigestHint}</span>
              </div>
              <ToggleSwitch
                checked={status.digestEnabled}
                busy={busy === 'digest'}
                disabled={busy !== null}
                onChange={(enabled) => void saveDigest({ digestEnabled: enabled })}
                label={t.settings.telegramDigest}
              />
            </div>
            {status.digestEnabled && (
              <div className="flex flex-wrap items-center gap-3">
                <label className="flex items-center gap-2 text-[14px]">
                  <span className="text-sub">{t.settings.telegramDigestTime}</span>
                  <select
                    value={status.digestHour}
                    disabled={busy !== null}
                    onChange={(event) => void saveDigest({ digestHour: Number(event.target.value) })}
                    className="h-10 rounded-full border border-line-strong bg-transparent px-4 text-[14px] text-ink disabled:opacity-60"
                  >
                    {HOURS.map((hour) => (
                      <option key={hour} value={hour}>
                        {`${String(hour).padStart(2, '0')}:00`}
                      </option>
                    ))}
                  </select>
                </label>
                <span className="text-[13px] text-muted">{t.settings.telegramDigestZone(status.timeZone)}</span>
              </div>
            )}
          </div>
        </>
      ) : (
        <div className="flex flex-col gap-3">
          <p className="m-0 max-w-[560px] text-[14px] leading-relaxed text-sub">{t.settings.telegramLede}</p>
          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => void connect()}
              disabled={busy !== null}
              className="flex h-10 items-center gap-2 rounded-full bg-accent px-[18px] text-[14px] font-semibold text-on-accent transition-colors hover:bg-accent-hover disabled:opacity-60"
            >
              {busy === 'connect' ? <Spinner size={15} /> : <Icon name="send" size={16} />}
              {t.settings.telegramConnect}
            </button>
            {pending && (
              <a
                href={pending.url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-[14px] font-medium text-ink underline underline-offset-4"
              >
                {t.settings.telegramOpenAgain}
              </a>
            )}
          </div>
          {pending && (
            <p className="m-0 flex items-center gap-2 text-[13px] text-muted" role="status">
              <Spinner size={13} />
              {t.settings.telegramWaiting}
            </p>
          )}
          {expired && <p className="m-0 text-[13px] text-muted">{t.settings.telegramExpired}</p>}
        </div>
      )}
      {error && <p className="m-0 text-[13px] text-danger">{t.settings.telegramFailed}</p>}
    </section>
  )
}
