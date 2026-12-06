import { useEffect, useState } from 'react'
import { api } from '../api/client'
import type { PushStatusDto } from '../api/dto/pushDto'
import { usePreferences } from '../context/PreferencesContext'
import { currentSubscription, disablePush, enablePush, pushBlocker } from '../pwa/pushNotifications'
import { Icon } from './Icon'
import { ToggleSwitch } from './ToggleSwitch'

/** Settings section: push notifications for important mail on this browser or installed app. */
export function PushSection() {
  const { t } = usePreferences()
  const [status, setStatus] = useState<PushStatusDto | null>(null)
  const [enabledHere, setEnabledHere] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const blocker = pushBlocker()

  useEffect(() => {
    api.push.status().then(setStatus).catch(() => setStatus(null))
    currentSubscription()
      .then((subscription) => setEnabledHere(subscription !== null))
      .catch(() => setEnabledHere(false))
  }, [])

  if (!status?.available) return null

  const toggle = async (enabled: boolean) => {
    setBusy(true)
    setError(null)
    try {
      setStatus(enabled ? await enablePush(status) : await disablePush())
      setEnabledHere(enabled)
    } catch {
      setError(Notification.permission === 'denied' ? t.settings.pushDenied : t.settings.pushFailed)
    } finally {
      setBusy(false)
    }
  }

  const blockerText = blocker === 'ios-browser' ? t.settings.pushIos : blocker === 'denied' ? t.settings.pushDenied : blocker ? t.settings.pushUnsupported : null
  return (
    <section className="flex flex-col gap-4 rounded-[20px] border border-line p-6">
      <h2 className="m-0 flex items-center gap-2 text-[17px] font-semibold">
        <Icon name="notifications" size={18} />
        {t.settings.push}
      </h2>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex max-w-[520px] flex-col gap-0.5">
          <span className="text-[14.5px] font-medium">{t.settings.pushThisDevice}</span>
          <span className="text-[13px] text-muted">{t.settings.pushHint}</span>
        </div>
        <ToggleSwitch
          checked={enabledHere}
          busy={busy}
          disabled={busy || (blocker !== null && !enabledHere)}
          onChange={(enabled) => void toggle(enabled)}
          label={t.settings.pushThisDevice}
        />
      </div>
      {status.devices > 0 && <p className="m-0 text-[13px] text-muted">{t.settings.pushDevices(status.devices)}</p>}
      {blockerText && !enabledHere && <p className="m-0 text-[13px] text-muted">{blockerText}</p>}
      {error && <p className="m-0 text-[13px] text-danger">{error}</p>}
    </section>
  )
}
